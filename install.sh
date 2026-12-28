#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLASMOID_TARGET="${HOME}/.local/share/plasma/plasmoids/org.myhub.plasma"
SERVICE_DIR="${HOME}/.config/systemd/user"
SERVICE_FILE="${SERVICE_DIR}/myhub-plasma.service"

mkdir -p "$(dirname "$PLASMOID_TARGET")" "$SERVICE_DIR"
ln -sfn "${SCRIPT_DIR}/plasmoid" "$PLASMOID_TARGET"

cat <<EOF > "$SERVICE_FILE"
[Unit]
Description=MyHub Plasma Local Backend (Weather, Moon, Fortune, News, Google Calendar & Tasks)
After=network-online.target graphical-session.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 ${SCRIPT_DIR}/backend/server.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now myhub-plasma.service

echo ""
echo "Installed MyHub Plasma!"
echo "  Widget symlink:  ${PLASMOID_TARGET}"
echo "  User service:    myhub-plasma.service (running on 127.0.0.1:18742)"
echo ""
echo "Next step: Right-click your KDE panel or desktop -> Add Widgets -> search 'MyHub Plasma'."
echo "Open Settings inside the widget to set your city, customize RSS feeds, or link Google Calendar/Tasks."
