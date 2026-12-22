"""Where the language model is, and how far it has got: what every model on this board behind an OpenAI-style
endpoint has in common -- the Ara240's connector on the i.MX (`connector.py`), llama.cpp's server on the Arduino
VENTUNO Q's NPU (`llama.py`). `main.py` builds the one the board has.

    source = LlamaServer(on_change=print)   # or AraConnector
    source.tools = [...]                    # what the probe carries: AgentService sets them
    source.start()                          # watched on its own thread from here on: AgentService starts it
    source.status()     # {"state": "loading", "detail": ..., "since": ..., "elapsed_s": 13, "typical_s": 20, ...}
    source.model()      # a strands model, for one request: once ready
    source.stop()       # the app stops: a server it started stops with it

| state           | when                                                                                    |
| --------------- | --------------------------------------------------------------------------------------- |
| `not installed` | nothing to run: the detail says what installs it                                        |
| `stopped`       | installed, not running: the Ara240's connector, started apart from the app              |
| `waiting`       | the connector's service waits for the Ara240's proxy after a boot, or 30 s after a failure |
| `loading`       | the server runs, its port not open yet or its model not loaded: `typical_s` in all      |
| `ready`         | the port answers, the model is listed, and a request with the tools was answered        |
| `failed`        | the server failed, or a request did; looked at again shortly                            |

Ready is not the port alone: once the port opens, one request carrying the agent's tools is put to the model --
nothing run, its answer dropped. It also has the server build its tool-call guide for those tools, seconds the
first request that carries them would otherwise wait.

**Another model, Amazon Bedrock say,** is another class with `ModelSource`'s members -- `model()` a strands
`BedrockModel` -- built in place of this one by `main.py`. The service, its tools, the prompt
and the pages do not change; a model with a wider window could take a longer recap (`chat.py`).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from threading import Event, Lock, Thread
from typing import TYPE_CHECKING, Callable, List, Optional, Protocol, Tuple

if TYPE_CHECKING:
    from strands.models import Model

# Sampling, per request, over the model's own default, which is greedy. The Ara240's connector 2.2 takes these three
# and none of its other llm_params -- no seed, no max_tokens; the repetition penalty only through our patch. Low: the
# same request finds much the same words, and set down already, another is taken (`service.py`). Never all three 0:
# greedy, the tool calls break.
TEMPERATURE = 0.3
TOP_K = 20
TOP_P = 0.8
# None: with one, the model writes more of its tool calls out as text, and repeats its guesses all the same.
# A repeated guess is checked once.
REPEAT_PENALTY = 1.0
REQUEST_TIMEOUT_S = 120.0   # one model call, a long prompt and a long answer with room to spare

LOOK_S = 5.0                # how often the server is looked at while it is not ready
READY_LOOK_S = 30.0         # and once it is
PORT_TIMEOUT_S = 3.0
PROBE_SYSTEM = "Answer with a single word."
PROBE_QUESTION = "Say ready."

CHECKING = "checking"            # before the first look, a moment after the start
NOT_INSTALLED = "not installed"
STOPPED = "stopped"
WAITING = "waiting"
LOADING = "loading"
READY = "ready"
FAILED = "failed"


class ModelSource(Protocol):
    """What `AgentService` asks of where its model is."""
    name: str
    lock: Lock              # held for each request to the model: it answers one at a time
    tools: List[dict]       # the agent's tools, as OpenAI lists them: what the probe carries

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def status(self) -> dict: ...

    def model(self) -> "Model": ...

    def ask_plain(self, system: str, question: str) -> str: ...

    def failed(self, error: Exception) -> None: ...


class ServedModel:
    """A model behind an OpenAI-style endpoint on this board, watched on a thread of its own. A subclass says where it
    is and what it is called, and what the board says of it while its port does not answer (`_local_state()`)."""
    URL = ""                # the endpoint, up to /v1
    MODEL_ID = ""           # as the server lists it
    NAME = ""               # for people: the model, and where it runs
    DEVICE = ""             # where it runs, in a word: the stream's bar and the Chat page say it
    LOAD_S = 0              # its load, typically: started to ready

    def __init__(self, on_change: Optional[Callable[[dict], None]] = None) -> None:
        self.name = self.NAME
        self.lock = Lock()
        self.tools: List[dict] = []
        self.on_change = on_change or (lambda status: None)
        self._state, self._detail, self._since = "", "", None
        self._wake = Event()
        self._watcher = Thread(target=self._watch, name="model", daemon=True)

    def start(self) -> None:
        """Watch the server from now on, on a thread of its own."""
        if not self._watcher.is_alive():
            self._watcher.start()

    def stop(self) -> None:
        """The app stops. Nothing here by default: a server not started by the app runs on."""

    @property
    def is_ready(self) -> bool:
        return self._state == READY

    def status(self) -> dict:
        """The state, why, and since when (epoch s) with how long ago -- the page's clock need not be the board's."""
        elapsed = int(time.time() - self._since) if self._since else None
        return {"state": self._state or CHECKING, "detail": self._detail, "since": self._since, "elapsed_s": elapsed,
                "typical_s": self.LOAD_S, "name": self.name, "device": self.DEVICE}

    def model(self) -> "Model":
        """strands' OpenAI model on the server, a tool call written out as text made the call (`repair.py`)."""
        from .repair import RepairingModel
        # max_retries 0: a request the server failed is not worth two more of a minute each.
        return RepairingModel(self.tools,
                              client_args={"api_key": "unused", "base_url": self.URL, "timeout": REQUEST_TIMEOUT_S,
                                           "max_retries": 0},
                              model_id=self.MODEL_ID, stream=False,
                              params={"temperature": TEMPERATURE, "top_p": TOP_P,
                                      "extra_body": {"top_k": TOP_K, "repeat_penalty": REPEAT_PENALTY}})

    def ask_plain(self, system: str, question: str) -> str:
        """One question with no tools, the model's answer to it: its choice among words (`finder.py`). Asked as a
        request's tool runs, `lock` held by it; the model answers one at a time anyway."""
        return self._post([{"role": "system", "content": system}, {"role": "user", "content": question}])

    def failed(self, error: Exception) -> None:
        """A request failed: say so, and look again now."""
        self._set(FAILED, f"a request failed ({type(error).__name__}); looking again", None)
        self._wake.set()

    def _local_state(self) -> Tuple[str, str, Optional[float]]:
        """The state, its detail and since when, from what the board says while the port does not answer."""
        raise NotImplementedError

    # --- watching ---------------------------------------------------------------------------------------------

    def _watch(self) -> None:
        while True:
            try:
                self._look()
            except Exception as error:          # the watcher must not die: it is the only one
                self._set(FAILED, f"{type(error).__name__}: {error}", None)
            self._wake.wait(READY_LOOK_S if self._state == READY else LOOK_S)
            self._wake.clear()

    def _look(self) -> None:
        if self._state == READY and self.lock.locked():
            return                              # a request is being answered: it is there
        models = self._listed_models()
        if models is None:
            self._set(*self._local_state())
        elif not models.get(self.MODEL_ID):
            self._set(LOADING, "the server answers, the model is not loaded yet", self._since)
        elif self._state != READY:
            if not self.lock.acquire(blocking=False):
                return
            try:
                self._probe()
                self._set(READY, "", None)
            except Exception as error:
                self._set(FAILED, f"the model did not answer a first request ({type(error).__name__}: {error})",
                          None)
            finally:
                self.lock.release()

    def _probe(self) -> None:
        self._post([{"role": "system", "content": PROBE_SYSTEM}, {"role": "user", "content": PROBE_QUESTION}],
                   self.tools)

    def _post(self, messages: List[dict], tools: Optional[List[dict]] = None) -> str:
        """One request to the server, with the agent's sampling: the answer's text."""
        body = {"model": self.MODEL_ID, "temperature": TEMPERATURE, "top_p": TOP_P, "top_k": TOP_K,
                "repeat_penalty": REPEAT_PENALTY, "messages": messages}
        if tools:
            body["tools"] = tools
        request = urllib.request.Request(f"{self.URL}/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S) as reply:
            return json.load(reply)["choices"][0]["message"].get("content") or ""

    def _listed_models(self) -> Optional[dict]:
        """The server's models and whether each is ready; None if its port does not answer, or not in time -- the
        Ara240's connector answers nothing else while it generates, llama.cpp's server not while it loads."""
        try:
            with urllib.request.urlopen(f"{self.URL}/models", timeout=PORT_TIMEOUT_S) as reply:
                return {model["id"]: bool(model.get("ready", True)) for model in json.load(reply).get("data", [])}
        except (OSError, ValueError, urllib.error.URLError):
            return None

    def _set(self, state: str, detail: str, since: Optional[float]) -> None:
        is_changed = (state, detail) != (self._state, self._detail)
        self._state, self._detail, self._since = state, detail, since
        if is_changed:
            self.on_change(self.status())


def describe_status(status: dict) -> str:
    """One line, for the console and the cloud: 'ready', 'not installed: ./install.sh installs it...', 'loading: ...,
    since 21:03:12, about 0:20 in all'."""
    state, detail, since, typical = status["state"], status["detail"], status["since"], status["typical_s"]
    if state == LOADING and since:
        detail = f"{detail}, since {time.strftime('%H:%M:%S', time.localtime(since))}, about {typical // 60}:" \
                 f"{typical % 60:02d} in all"
    return f"{state}: {detail}" if detail else state


def describe_unready(status: dict) -> str:
    """Why a request cannot be put to the model now, in a sentence."""
    state, detail = status["state"], status["detail"]
    if state == NOT_INSTALLED:
        return f"The language model is not installed on this board: {detail}."
    if state == STOPPED:
        return f"The language model is installed but not running: {detail}."
    if state == WAITING:
        return f"The language model's service is {detail}: it loads the model after that, minutes."
    if state == LOADING:
        left = max(0, int(status["typical_s"] - (time.time() - status["since"]))) if status["since"] else 0
        when = f"about {left // 60 + 1} min left" if left >= 60 else f"about {left} s left" if left else "nearly done"
        return f"The language model is loading onto the {status['device']}: {when}."
    if state == FAILED:
        return f"The language model is not answering: {detail}."
    return "The language model is being looked for: ask again in a moment."
