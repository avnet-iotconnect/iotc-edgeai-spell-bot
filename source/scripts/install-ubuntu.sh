#!/usr/bin/env bash
# What the demo needs from Ubuntu's packages, on the Arduino VENTUNO Q. As root: ../install.sh runs it with sudo.
#
# Most are on the image already; they are named so that an image without them gets them. Only what is missing is
# installed, and never with recommends: gstreamer1.0-plugins-bad's would upgrade Mesa, the desktop's graphics.
set -e

packages=(
  python3-venv                   # the app's venv
  python3-gi                     # gi, with Gst and GstVideo: the camera and the stream
  gir1.2-gstreamer-1.0
  gir1.2-gst-plugins-base-1.0
  gstreamer1.0-plugins-good      # v4l2src, jpegdec, v4l2h264enc: the camera and the board's H.264 encoder
  gstreamer1.0-plugins-bad       # h264parse: without it the stream is encoded by x264 instead
  ocl-icd-libopencl1             # libOpenCL.so.1, which llama.cpp's release build is linked against (../llm/)
  qcom-fastrpc-dev               # libcdsprpc.so, by which llama.cpp reaches the NPU
)

missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f '${db:Status-Status}' $package 2> /dev/null | grep -qx installed; then
    missing+=($package)
  fi
done

if [ ${#missing[@]} -eq 0 ]; then
  echo "Ubuntu packages: all there"
  exit 0
fi

# A fresh image's unattended-upgrades may hold apt for a while: wait for it rather than fail.
echo "Ubuntu packages: installing ${missing[*]}"
apt-get -q -o DPkg::Lock::Timeout=600 update
apt-get -q -y -o DPkg::Lock::Timeout=600 install --no-install-recommends "${missing[@]}"
