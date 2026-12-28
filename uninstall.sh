#!/usr/bin/env bash
set -euo pipefail

systemctl --user disable --now myhub-plasma.service 2>/dev/null || true
rm -f "${HOME}/.config/systemd/user/myhub-plasma.service"
rm -f "${HOME}/.local/share/plasma/plasmoids/org.myhub.plasma"
systemctl --user daemon-reload

echo "Uninstalled MyHub Plasma widget and user service."
echo "(Your personal config in ~/.config/myhub-plasma/ was left intact.)"
