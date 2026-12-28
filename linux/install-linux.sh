#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SERVICE_DIR="${HOME}/.config/systemd/user"
SERVICE_FILE="${SERVICE_DIR}/myhub-plasma.service"
APP_DIR="${HOME}/.local/share/applications"
ICON_DIR="${HOME}/.local/share/icons/hicolor/scalable/apps"

chmod +x "${SCRIPT_DIR}/myhub-desktop.sh"
mkdir -p "$SERVICE_DIR" "$APP_DIR" "$ICON_DIR"

cp "${SCRIPT_DIR}/myhub-icon.svg" "${ICON_DIR}/myhub.svg"

cat <<EOF > "$SERVICE_FILE"
[Unit]
Description=MyHub Local Backend (Weather, Moon, Fortune, News, Google Calendar & Tasks)
After=network-online.target graphical-session.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 ${ROOT_DIR}/backend/server.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF

cat <<EOF > "${APP_DIR}/myhub.desktop"
[Desktop Entry]
Type=Application
Name=MyHub
Comment=All-in-one Weather, Moon Phase, Daily Fortune, Google Calendar, Google Tasks, and Shuffled News
Exec=${SCRIPT_DIR}/myhub-desktop.sh
Icon=myhub
Terminal=false
Categories=Utility;Network;
StartupWMClass=127.0.0.1__18742
EOF

systemctl --user daemon-reload
systemctl --user enable --now myhub-plasma.service
update-desktop-database "$APP_DIR" 2>/dev/null || true

echo ""
echo "Installed MyHub for Linux (GNOME / XFCE / Cinnamon / COSMIC / Hyprland / Sway)!"
echo "  App launcher:  ${APP_DIR}/myhub.desktop"
echo "  User service:  myhub-plasma.service (http://127.0.0.1:18742)"
echo ""
echo "Launch 'MyHub' from your application menu or pin it to your dock."
