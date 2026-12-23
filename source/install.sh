#!/usr/bin/env bash
# Install the tiles demo on the board, where its package was unpacked (README.md):
#
#   ./install.sh
#
# On the FRDM-IMX95 as root. On the Arduino VENTUNO Q (Ubuntu) as your user: sudo asks for your password once, at
# the start, for what comes from Ubuntu's packages; the rest is yours.
#
# Again after unpacking a newer package over it: config/ -- the calibration, the device's identity -- is not in the
# package and stays, and neither is the language model, checked rather than fetched again. Then ./run.sh.
# The language model: on the VENTUNO Q, llama.cpp and its model on the NPU (llm/), which the demo starts itself; on
# the i.MX with an Ara240, the card's (connector/), started at every boot; without one, that is left out, and
# connector/install.sh adds it once the card is in.
set -e
cd "$(dirname "$(readlink -f "$0")")"

if grep -qs fsl,imx95 /proc/device-tree/compatible; then
  board=imx
elif grep -qs ^ID=ubuntu /etc/os-release; then
  board=ubuntu
else
  echo "This is neither the FRDM-IMX95 nor an Ubuntu board (the Arduino VENTUNO Q): nothing installed."
  exit 1
fi

if [ $board = imx ]; then
  scripts/install-ch341.sh
else
  if [ "$(id -u)" = 0 ]; then
    echo "Run ./install.sh as your user, not as root: it asks for sudo itself, and the demo runs as you."
    exit 1
  fi
  echo "Checking the Ubuntu packages the demo needs. sudo may ask for your password."
  sudo scripts/install-ubuntu.sh
fi

if [ ! -d venv ]; then
  echo "Creating the Python Virtual environment in venv/. This may take some time..."
  # --system-site-packages: the system's gi, and on the i.MX its numpy, cv2 and tflite_runtime (src/requirements.txt).
  python3 -m venv --system-site-packages venv
fi
. venv/bin/activate
scripts/install.sh
deactivate

if [ $board = ubuntu ]; then
  echo
  echo "The language model for the agent command and the Chat page, on the NPU (llm/): 4.5 GB, minutes."
  llm/install.sh
elif grep -qx 0x1e58 /sys/bus/pci/devices/*/vendor; then       # the Ara240, on PCIe
  echo
  echo "An Ara240 is in the board: installing its language model (connector/)."
  connector/install.sh
  connector/install-service.sh
else
  echo
  echo "No Ara240 in the board: the agent command and the Chat page stay off."
  echo "With one later: ./install.sh again, or connector/install.sh, then connector/install-service.sh."
fi

echo
echo "Use this certificate to register the device with /IOTCONNECT (config/device-cert.pem):"
cat config/device-cert.pem
echo "Then download the device's iotcDeviceConfig.json into config/."
echo
echo "Done. Start the demo: ./run.sh -- the calibration pages on http://<board>:8080, and /IOTCONNECT once the"
echo "camera is calibrated and the device's files are in config/ (start it again after either)."
echo "At every boot: scripts/install-service.sh"
