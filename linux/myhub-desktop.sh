#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
if [ -f "${ROOT_DIR}/backend/server.py" ]; then
  BACKEND_SCRIPT="${ROOT_DIR}/backend/server.py"
else
  BACKEND_SCRIPT="/usr/share/myhub/backend/server.py"
fi
URL="http://127.0.0.1:18742"

# Ensure local backend is running
if ! curl -sf "${URL}/api/health" >/dev/null 2>&1; then
  if systemctl --user list-unit-files myhub.service >/dev/null 2>&1; then
    systemctl --user start myhub.service || true
  elif systemctl --user list-unit-files myhub-plasma.service >/dev/null 2>&1; then
    systemctl --user start myhub-plasma.service || true
  else
    nohup /usr/bin/python3 "${BACKEND_SCRIPT}" >/tmp/myhub-backend.log 2>&1 &
  fi
  for _ in $(seq 1 20); do
    curl -sf "${URL}/api/health" >/dev/null 2>&1 && break
    sleep 0.25
  done
fi

# 1. Prefer native WebKitGTK window via pywebview if installed
if python3 -c "import webview" >/dev/null 2>&1; then
  exec python3 -c "import webview; webview.create_window('MyHub', '${URL}', width=1020, height=720, background_color='#111420'); webview.start()"
fi

# 2. Otherwise open a clean frameless app window in a Chromium-family browser
for browser in chromium chromium-browser google-chrome google-chrome-stable brave-browser vivaldi microsoft-edge; do
  if command -v "$browser" >/dev/null 2>&1; then
    exec "$browser" --app="${URL}" --window-size=1020,720
  fi
done

# 3. Universal fallback: default browser
exec xdg-open "${URL}"
