"""Which board this is, by its device tree, as install.sh tells them apart: the FRDM-IMX95 (NXP), or a Qualcomm one,
the Arduino VENTUNO Q. Neither on a PC."""

from pathlib import Path


def is_imx() -> bool:
    return _is_compatible(b"fsl,imx95")


def is_qualcomm() -> bool:
    return _is_compatible(b"qcom,")


def _is_compatible(marker: bytes) -> bool:
    try:
        return marker in Path("/proc/device-tree/compatible").read_bytes()
    except OSError:
        return False
