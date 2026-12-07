#!/usr/bin/env bash
# One-time setup: system packages, Python libraries, and the flag images.
set -euo pipefail
cd "$(dirname "$0")"

# ffmpeg + Noto Arabic fonts (Debian/Ubuntu). Skip if already installed.
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get install -y ffmpeg fonts-noto-core fonts-noto-color-emoji libraqm0 || true
fi

python3 -m pip install -r requirements.txt

# Render every flag from the flag-icons package to flags/<code>.png (800px wide)
(cd tools && npm install --no-audit --no-fund && node render_flags.js)

mkdir -p out check
echo "Setup complete."
