#!/usr/bin/env bash
# Start the demo (../run.sh) at every boot, as the systemd service tiles, from where ../install.sh installed it.
# On the i.MX as root. On the VENTUNO Q as your user: sudo asks for your password, and the service runs as you.
#
#   scripts/install-service.sh            install it, and start it now
#   scripts/install-service.sh --remove   stop it, and take it out of /etc/systemd/system
#
# Logs: journalctl -u tiles -f. Again after moving this directory: the service names its path.
set -e

if [ "$(id -u)" != 0 ]; then
  exec sudo "$(readlink -f "$0")" "$@"
fi
cd "$(dirname "$(readlink -f "$0")")/.."

UNIT=/etc/systemd/system/tiles.service

if [ "$1" = "--remove" ]; then
  systemctl disable --now tiles.service 2> /dev/null || true
  rm -f "$UNIT"
  systemctl daemon-reload
  echo "Removed the service tiles. Start the demo by hand: ./run.sh"
  exit 0
fi

sed -e "s|@DIR@|$PWD|g" -e "s|@USER@|${SUDO_USER:-root}|g" scripts/systemd/tiles.service > "$UNIT"
systemctl daemon-reload
systemctl enable tiles.service
systemctl restart tiles.service
echo "The service tiles is starting, and will at every boot. Logs: journalctl -u tiles -f"
