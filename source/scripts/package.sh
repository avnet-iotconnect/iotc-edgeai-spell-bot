#!/usr/bin/env bash
# The package either board installs from: tiles.tgz, at the top of this tree, unpacked on the board as README.md
# says. Everything that runs on a board -- the i.MX's with build-ch341.sh, for a kernel files/ch341/ has no driver
# for, and the Ara240's connector/ without its venv or log; Ubuntu's apt list and llm/'s scripts, which fetch the
# NPU's model -- nothing per rig (config/), nothing only the PC uses (training/, agenttools/). Owned by root, so on
# the i.MX it unpacks as root's; a user unpacking it owns it.
set -e
cd "$(dirname "$(readlink -f "$0")")/.."

tar czf tiles.tgz --exclude=__pycache__ --owner=0 --group=0 \
  install.sh run.sh README.md src web files \
  scripts/install.sh scripts/install-ch341.sh scripts/build-ch341.sh scripts/install-ubuntu.sh \
  scripts/install-service.sh scripts/systemd \
  connector/install.sh connector/run.sh connector/apply-patch.sh connector/connector-openai-fix.patch connector/config \
  connector/install-service.sh connector/iotc-aaf-connector.service \
  llm/install.sh llm/run.sh
ls -l tiles.tgz
