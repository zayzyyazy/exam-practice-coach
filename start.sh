#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"
export EXAM_COACH_ROOT="$APP_DIR"
echo "==> Exam Practice Coach"
echo "    $APP_DIR"
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
.venv/bin/pip install -q -r requirements.txt
.venv/bin/pip uninstall streamlit -y -q 2>/dev/null || true
[[ -d node_modules ]] || npm install
lsof -ti :1420,:8765 2>/dev/null | xargs kill -9 2>/dev/null || true
echo "==> Launching desktop app…"
npm run tauri:dev
