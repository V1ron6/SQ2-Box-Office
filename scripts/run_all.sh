#!/usr/bin/env bash
# Runs steps 1-4 end to end.   Usage: ./run_all.sh /path/to/challenge.mp4
set -euo pipefail
MP4="${1:?usage: run_all.sh challenge.mp4}"
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
echo "[*] work dir: $WORK"
python3 "$HERE/01_atoms.py" "$MP4"
python3 "$HERE/02_extract_patch.py" "$MP4" "$WORK/patched.elf"
bash "$HERE/03_capture.sh" "$WORK/patched.elf" "$WORK/out.bin"
python3 "$HERE/04_solve.py" "$WORK/out.bin"
echo "[*] artifacts kept in $WORK"
