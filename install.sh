#!/bin/sh
# SimulSub 安裝腳本／SimulSub installer
#   curl -fsSL https://raw.githubusercontent.com/CHC108/SimulSub-app/main/install.sh | sh
#   完整版（含本機 Whisper）／Full version with local Whisper:
#   curl -fsSL https://raw.githubusercontent.com/CHC108/SimulSub-app/main/install.sh | sh -s -- --full
set -eu

ASSET="SimulSub.zip"
[ "${1:-}" = "--full" ] && ASSET="SimulSub-Full.zip"
URL="https://github.com/CHC108/SimulSub-app/releases/latest/download/$ASSET"
# 只接受用 SimulSub 自己的憑證簽名的 app／Only accept apps signed with SimulSub's own certificate
REQUIREMENT='identifier "io.github.simulsub" and certificate leaf = H"ce9b3ef136e7a2e0a54429849fe05af7aed6a268"'

fail() { echo "✗ $1" >&2; exit 1; }

[ "$(uname -s)" = "Darwin" ] || fail "只支援 macOS／macOS only"
[ "$(uname -m)" = "arm64" ] || fail "需要 Apple Silicon／Apple Silicon required"
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || fail "需要 macOS 14 以上／macOS 14 or later required"
pgrep -xq SimulSub && fail "請先結束 SimulSub 再安裝／Quit SimulSub first"

if [ -w /Applications ]; then DEST=/Applications; else DEST="$HOME/Applications"; mkdir -p "$DEST"; fi

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

echo "下載中／Downloading ${ASSET}…"
curl -fL --progress-bar "$URL" -o "$TMP/SimulSub.zip"
ditto -x -k "$TMP/SimulSub.zip" "$TMP"
[ -d "$TMP/SimulSub.app" ] || fail "下載的檔案裡找不到 SimulSub.app／SimulSub.app not found in the download"
codesign --verify --deep --strict "-R=$REQUIREMENT" "$TMP/SimulSub.app" 2>/dev/null \
  || fail "簽名不符，已停止安裝／Signature check failed, nothing was installed"

if [ -e "$DEST/SimulSub.app" ]; then
  OLD="$HOME/.Trash/SimulSub $(date +%Y%m%d-%H%M%S).app"
  mv "$DEST/SimulSub.app" "$OLD"
  echo "舊版已移到垃圾桶／Moved the old version to the Trash"
fi
mv "$TMP/SimulSub.app" "$DEST/SimulSub.app"

echo "✓ 已安裝到／Installed to $DEST/SimulSub.app"
open "$DEST/SimulSub.app"
