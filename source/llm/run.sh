#!/usr/bin/env bash
# llama.cpp's server, with the model install.sh fetched, on the NPU: OpenAI's API on port 18080 of this board alone.
# The app starts it, logging to llm/server.log, and stops it as it stops (src/applib/agent/llama.py). By hand, in the
# foreground, to try the model without the app -- which then uses this one rather than start its own:
#
#   llm/run.sh
#
# The 7B model does not fit one of the NPU's sessions (~3 GB of its address space each): split over four. The
# backend's default buffers, 1 GB, fail to map; 256 MB do. Both as Arduino's own llama.cpp image sets them.
# The model reads 8192 tokens and writes 512 at most, a request; the OpenCL backend finds no GPU driver, and says so.
#
# Stop it with Ctrl-C or SIGTERM, never kill -9: a server killed, or crashed, keeps its NPU memory (~6 GB) mapped
# until the board restarts, and no server loads the model again until then. A hangup, the terminal closed, would do
# the same: ignored, so the server runs on, and the app uses it.
set -e
cd "$(dirname "$(readlink -f "$0")")"
trap '' HUP

export LD_LIBRARY_PATH=$PWD/llama.cpp/lib ADSP_LIBRARY_PATH=$PWD/llama.cpp/lib
export GGML_HEXAGON_DEVICES=4 GGML_HEXAGON_MBUF=256,256
exec llama.cpp/bin/llama-server -m models/Qwen2.5-7B-Instruct-Q4_0.gguf --alias Qwen2.5-7B-Instruct \
  --device HTP0,HTP1,HTP2,HTP3 -ngl 99 -c 8192 -n 512 --jinja --host 127.0.0.1 --port 18080 "$@"
