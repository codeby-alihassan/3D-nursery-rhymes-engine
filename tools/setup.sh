#!/usr/bin/env bash
# Installs the studio on Linux or macOS with one command: bash tools/setup.sh
# It creates .venv in the project folder and changes nothing else. Run it again at any time.
#   --basic    without word recognition and singing voices
#   --voices   also download the built-in singer (330 MB, not needed for a finished song)
set -euo pipefail
cd "$(dirname "$0")/.."
EXTRA='.[voice,test]'; VOICES=0
for a in "$@"; do case "$a" in --basic) EXTRA='.[test]' ;; --voices) VOICES=1 ;; *) echo "unknown option $a"; exit 2 ;; esac; done
have() { command -v "$1" >/dev/null 2>&1; }

echo "1/4 ffmpeg and system libraries"
if [ "$(uname)" = Linux ] && have apt-get && [ "$(id -u)" = 0 ]; then
  MISS=''; have ffmpeg || MISS='ffmpeg'
  for p in libx11-6 libxrender1 libxfixes3 libxi6 libxkbcommon0 libxext6 libsm6 libice6 libgl1; do dpkg -s "$p" >/dev/null 2>&1 || MISS="$MISS $p"; done
  if [ -n "$MISS" ]; then apt-get update -qq || true; apt-get install -y -qq $MISS; fi
fi
have ffmpeg || { echo "ffmpeg is missing. Linux: sudo apt-get install -y ffmpeg    macOS: brew install ffmpeg"; exit 1; }

echo "2/4 Python 3.13"
if [ ! -x .venv/bin/python ]; then
  if have python3.13; then python3.13 -m venv .venv
  elif have uv; then uv venv --seed --python 3.13 .venv
  else echo "Python 3.13 is missing (Blender needs exactly this version). Get it from python.org, or install 'uv' and run this again."; exit 1; fi
fi

echo "3/4 packages (Blender alone is about 350 MB)"
.venv/bin/python -m pip install --quiet --disable-pip-version-check -e "$EXTRA"

echo "4/4 check"
if [ "$VOICES" = 1 ]; then .venv/bin/python -m studio voices; fi
.venv/bin/python -m studio doctor
echo
echo "Installed. Use the studio with:  .venv/bin/python -m studio"
