#!/usr/bin/env bash
# Deploy Exam Practice Coach to Desktop
set -euo pipefail

SRC="/Users/zay/Desktop/LLM projects/exam_practice/exam_practice_app"
DEST="$HOME/Desktop/Exam Practice Coach"
APP_SRC=$(find "$SRC/src-tauri" -name "Exam Practice Coach.app" -path "*/release/bundle/macos/*" 2>/dev/null | head -1)

echo "==> Syncing project to Desktop..."
mkdir -p "$DEST"
rsync -a --delete \
  --exclude 'src-tauri/target' \
  --exclude '__pycache__' \
  --exclude '.git' \
  "$SRC/" "$DEST/"

echo "==> Installing npm deps (if needed)..."
cd "$DEST"
[[ -d node_modules ]] || npm install --silent

echo "==> Copying .app to Desktop..."
if [[ -n "${APP_SRC:-}" && -d "$APP_SRC" ]]; then
  rm -rf "$HOME/Desktop/Exam Practice Coach.app"
  cp -R "$APP_SRC" "$HOME/Desktop/Exam Practice Coach.app"
  DMG=$(find "$(dirname "$APP_SRC")/../dmg" -name "*.dmg" 2>/dev/null | head -1)
  [[ -f "$DMG" ]] && cp "$DMG" "$HOME/Desktop/"
else
  echo "Warning: no built .app found — run npm run tauri:build first"
fi

cat > "$HOME/Desktop/Launch Exam Practice Coach.command" << 'LAUNCH'
#!/bin/bash
cd "$HOME/Desktop/Exam Practice Coach"
chmod +x start.sh
./start.sh
LAUNCH
chmod +x "$HOME/Desktop/Launch Exam Practice Coach.command"

echo "==> Done."
echo "    Folder:  $DEST"
echo "    App:     $HOME/Desktop/Exam Practice Coach.app"
echo "    Launch:  $HOME/Desktop/Launch Exam Practice Coach.command"
