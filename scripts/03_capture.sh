#!/usr/bin/env bash
# Step 3: run the patched binary for a few seconds and capture its terminal output.
# The program animates forever, so we cap both time and bytes.
# RUN THIS ONLY IN A SANDBOX / VM. It is small and only uses write/exit syscalls,
# but it is still an unknown binary.
#
# Usage: ./03_capture.sh patched.elf [out.bin]
set -euo pipefail
BIN="${1:?usage: 03_capture.sh patched.elf [out.bin]}"
OUT="${2:-out.bin}"
chmod +x "$BIN"
# stdin from /dev/null, 3 s timeout, keep the first 300 KB (several full frames)
timeout 3 "$BIN" < /dev/null 2>/dev/null | head -c 300000 > "$OUT" || true
echo "captured $(wc -c < "$OUT") bytes -> $OUT"
