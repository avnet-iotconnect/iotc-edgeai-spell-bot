#!/usr/bin/env bash
# The tiles demo, on the board, in the venv install.sh made: the calibration pages on http://<board>:8080, and
# /IOTCONNECT -- commands, telemetry, the stream -- once the camera is calibrated and the device's files are in
# config/. Ctrl-C to stop.
#
#   ./run.sh                # the pages, /IOTCONNECT, the console
#   ./run.sh --no-iotc      # without the cloud
#   ./run.sh --no-webapp    # without the pages
set -e
cd "$(dirname "$(readlink -f "$0")")"

# What the i.MX image brings, and on Ubuntu pip with gi from the system (src/requirements.txt): stop here rather
# than part-way through. The letters' interpreter is tflite_runtime on the i.MX, LiteRT elsewhere.
venv/bin/python -c "import numpy, cv2, gi"
venv/bin/python -c "import tflite_runtime" 2> /dev/null || venv/bin/python -c "import ai_edge_litert"

# As root (the i.MX), the CPUs at full speed, so the camera, the tiles and the stream keep up; 'ondemand' again
# after a reboot. As a user (the VENTUNO Q) they stay as the system has them.
if [ "$(id -u)" = 0 ]; then
  for governor in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    echo performance > $governor
  done
fi

export PYTHONUNBUFFERED=1
exec venv/bin/python src/main.py --host :: "$@"
