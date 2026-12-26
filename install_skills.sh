#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$SCRIPT_DIR/skills"
DST="${HOME}/.gemini/antigravity/skills"
mkdir -p "$DST"

for dir in "$SRC"/*/; do
  name="$(basename "$dir")"
  mkdir -p "$DST/$name"
  cp -R "$dir"* "$DST/$name/"
  echo "Installed skill: $name -> $DST/$name"
done
echo "All skills installed!"
