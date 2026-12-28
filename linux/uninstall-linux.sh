#!/usr/bin/env bash
set -euo pipefail

systemctl --user disable --now myhub-plasma.service 2>/dev/null || true
rm -f "${HOME}/.config/systemd/user/myhub-plasma.service"
rm -f "${HOME}/.local/share/applications/myhub.desktop"
rm -f "${HOME}/.local/share/icons/hicolor/scalable/apps/myhub.svg"
systemctl --user daemon-reload
update-desktop-database "${HOME}/.local/share/applications" 2>/dev/null || true

echo "Uninstalled MyHub Linux desktop launcher and user service."
echo "(Your personal config in ~/.config/myhub-plasma/ was left intact.)"
