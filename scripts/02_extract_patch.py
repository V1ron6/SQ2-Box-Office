#!/usr/bin/env python3
"""Step 2: pull the hidden poem + ELF header out of the trailing 'free' atom,
overwrite the first 64 bytes of the video with it, write patched.elf.

Usage: python3 02_extract_patch.py challenge.mp4 [patched.elf]
"""
import re, struct, sys

src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else 'patched.elf'
d = bytearray(open(src, 'rb').read())

# find the LAST free atom (the one after mdat)
i, last = 0, None
while i < len(d):
    size, typ = struct.unpack('>I4s', bytes(d[i:i+8]))
    if typ == b'free':
        last = (i, size)
    if size == 0:
        break
    i += size
off, size = last
body = bytes(d[off+8:off+size])

# poem = the leading printable text
poem = re.match(rb'[\x20-\x7e\n]+', body).group().decode()
print("--- poem ---")
print(poem.strip())

# the ELF header is stored as 128 hex chars starting with 7f454c46
m = re.search(rb'7f454c46[0-9a-f]{120}', body)
hdr = bytes.fromhex(m.group().decode())
assert len(hdr) == 64
print("--- ELF header (64 bytes) ---")
print(hdr.hex())

d[:64] = hdr                      # "sixty-four runes overwrite"
open(dst, 'wb').write(d)
print(f"wrote {dst}")
