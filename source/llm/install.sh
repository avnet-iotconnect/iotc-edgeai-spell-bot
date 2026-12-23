#!/usr/bin/env bash
# The language model on the Arduino VENTUNO Q's NPU, for the app's `agent` command and the Chat page: llama.cpp's
# release build for Snapdragon, and Qwen2.5-7B-Instruct quantized for it, both into this directory. As your user,
# once the app's venv is made -- ../install.sh runs this:
#
#   llm/install.sh
#
# 4.5 GB, minutes; again, it checks what is there. The app starts the server itself (run.sh). What it needs from
# Ubuntu -- the OpenCL loader llama.cpp is linked against, libcdsprpc.so for the NPU -- ../scripts/install-ubuntu.sh
# installs.
set -e
cd "$(dirname "$(readlink -f "$0")")"

BUILD=b13581
if [ ! -x llama-$BUILD/bin/llama-server ]; then
  echo "Fetching llama.cpp $BUILD for the NPU (30 MB)..."
  rm -rf llama-b* llama.tar.gz
  curl -fsSL -o llama.tar.gz \
    https://github.com/ggml-org/llama.cpp/releases/download/$BUILD/llama-$BUILD-bin-linux-arm64-snapdragon.tar.gz
  echo "a72d64c942e139969c426d688849766d77d6835c0f39f0cb891a295d75e3b7dd  llama.tar.gz" | sha256sum -c --quiet
  tar xzf llama.tar.gz
  rm llama.tar.gz
  ln -sfn llama-$BUILD llama.cpp
fi

echo "Fetching Qwen2.5-7B-Instruct, Q4_0 for the NPU (4.4 GB), into llm/models; a re-run checks what is there..."
../venv/bin/hf download bartowski/Qwen2.5-7B-Instruct-GGUF Qwen2.5-7B-Instruct-Q4_0.gguf \
  --revision 8911e8a47f92bac19d6f5c64a2e2095bd2f7d031 --local-dir models
