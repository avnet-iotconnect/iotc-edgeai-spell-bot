"""The language model on the Ara240, on the FRDM-IMX95: behind NXP's eIQ AAF Connector (`connector/`), its own
process and venv on this board, port 3000, at boot as the service iotc-aaf-connector. Optional, and minutes to load.
Watched as `source.py` says; while its port does not answer, its process, its service and its install say how far
it has got.

    ara = AraConnector(on_change=print)     # as source.py's ServedModel; status()'s typical_s is ~6 min
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional, Tuple

from .source import FAILED, LOADING, NOT_INSTALLED, PORT_TIMEOUT_S, STOPPED, WAITING, ServedModel

SERVICE = "iotc-aaf-connector"              # connector/install-service.sh
CONNECTOR_DIR = Path(__file__).resolve().parents[3] / "connector"


class AraConnector(ServedModel):
    URL = "http://127.0.0.1:3000/v1"        # connector/run.sh and its service: on the board, beside the app
    MODEL_ID = "Qwen2.5-7B-Instruct"
    NAME = "Qwen2.5-7B-Instruct on the Ara240"
    DEVICE = "Ara240"
    LOAD_S = 345                            # the connector started to its port open

    def _local_state(self) -> Tuple[str, str, Optional[float]]:
        """What this board says about a connector whose port does not answer: its process, its service, its
        install."""
        started = _process_started(b"bin/connector")
        if started is not None:
            return LOADING, "loading the model onto the Ara240", started
        active, sub = _service_state()
        if active == "activating":
            return WAITING, ("restarting after a failure" if sub == "auto-restart"
                             else "waiting for the Ara240's proxy"), None
        if active == "failed":
            return FAILED, f"the service failed: journalctl -u {SERVICE}", None
        if not active and not (CONNECTOR_DIR / "venv" / "bin" / "connector").exists():
            return NOT_INSTALLED, "connector/install.sh installs it, with an Ara240, and the model (11 GB)", None
        return STOPPED, "connector/run.sh starts it, connector/install-service.sh at every boot", None


def _service_state() -> Tuple[str, str]:
    """The service's ActiveState and SubState; ("", "") when there is no such service, or no systemd."""
    try:
        shown = subprocess.run(["systemctl", "show", SERVICE, "--property=LoadState,ActiveState,SubState"],
                               capture_output=True, text=True, timeout=PORT_TIMEOUT_S).stdout
    except (OSError, subprocess.SubprocessError):
        return "", ""
    values = dict(line.split("=", 1) for line in shown.splitlines() if "=" in line)
    if values.get("LoadState") != "loaded":
        return "", ""
    return values.get("ActiveState", ""), values.get("SubState", "")


def _process_started(marker: bytes) -> Optional[float]:
    """When the process whose command line holds `marker` started, in epoch seconds; None if none runs."""
    try:
        boot = next(float(line.split()[1]) for line in Path("/proc/stat").read_text().splitlines()
                    if line.startswith("btime "))
    except (OSError, StopIteration):
        return None
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if marker not in (entry / "cmdline").read_bytes():
                continue
            # Field 22, starttime in clock ticks after boot: the 20th after the command name's closing parenthesis.
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
            return boot + int(fields[19]) / os.sysconf("SC_CLK_TCK")
        except (OSError, IndexError, ValueError):
            continue
    return None
