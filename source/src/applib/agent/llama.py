"""The language model on the NPU of the Arduino VENTUNO Q: llama.cpp's server (`llm/`), port 18080 of this board
alone. Ready in seconds, so not a service of its own: the app starts it (`llm/run.sh`) when it is installed and no
server answers there already, logging to llm/server.log, and stops it as the app stops. A server started by hand
(`llm/run.sh`) is used as it is, and runs on after the app.

Stopped only by SIGTERM, which it takes in under a second, and started once, not again if it stops: a server
killed (SIGKILL, a crash, a hangup) or failing leaves the NPU memory it had mapped, ~6 GB, mapped until the board
restarts (kernel 6.8.0-1093-qcom), and no server loads the model again. Hence its own session: the terminal's
Ctrl-C and hangup go to the app, which stops it.

    llama = LlamaServer(on_change=print)    # as source.py's ServedModel
"""

from __future__ import annotations

import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional, Tuple

from .source import FAILED, LOADING, NOT_INSTALLED, PORT_TIMEOUT_S, ServedModel

LLM_DIR = Path(__file__).resolve().parents[3] / "llm"
SERVER = LLM_DIR / "llama.cpp" / "bin" / "llama-server"     # llm/install.sh
MODEL_FILE = LLM_DIR / "models" / "Qwen2.5-7B-Instruct-Q4_0.gguf"
STOP_S = 20.0               # a server that does not stop on SIGTERM in this long is killed, its NPU memory lost


class LlamaServer(ServedModel):
    URL = "http://127.0.0.1:18080/v1"       # llm/run.sh
    MODEL_ID = "Qwen2.5-7B-Instruct"        # its --alias
    NAME = "Qwen2.5-7B-Instruct on the NPU"
    DEVICE = "NPU"
    LOAD_S = 20                             # 8 s with the model in the page cache, ~20 after a boot

    def __init__(self, on_change=None) -> None:
        super().__init__(on_change)
        self._process: Optional[subprocess.Popen] = None
        self._started: Optional[float] = None   # epoch s, the server's start

    def stop(self) -> None:
        """The server the app started, stopped; one started by hand runs on."""
        process = self._process
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(STOP_S)
        except subprocess.TimeoutExpired:
            process.kill()

    def _local_state(self) -> Tuple[str, str, Optional[float]]:
        """The server the app started, one started by hand that is loading, or one started now: the model is not
        listed."""
        if self._process is not None:
            code = self._process.poll()
            if code is None:
                return LOADING, "loading the model onto the NPU", self._started
            return FAILED, (f"llama-server stopped (exit {code}), llm/server.log says why: restart the demo, or the "
                            "board if it says fastrpc_mmap failed"), None
        if self._is_answering():
            return LOADING, "a llama-server started apart from the app is loading the model", None
        if not SERVER.exists() or not MODEL_FILE.exists():
            return NOT_INSTALLED, "./install.sh installs it: llama.cpp and the model, 4.4 GB (llm/install.sh)", None
        with open(LLM_DIR / "server.log", "wb") as log:
            self._process = subprocess.Popen([str(LLM_DIR / "run.sh")], stdin=subprocess.DEVNULL, stdout=log,
                                             stderr=subprocess.STDOUT, start_new_session=True)
        self._started = time.time()
        return LOADING, "starting llama-server, the model onto the NPU", self._started

    def _is_answering(self) -> bool:
        """Whether a server has the port, loading (503) or not."""
        try:
            with urllib.request.urlopen(f"{self.URL.removesuffix('/v1')}/health", timeout=PORT_TIMEOUT_S):
                return True
        except urllib.error.HTTPError:
            return True
        except (OSError, ValueError):
            return False
