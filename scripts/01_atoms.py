#!/usr/bin/env python3
"""Step 1: list the top-level MP4 atoms and flag anything suspicious.

Usage: python3 01_atoms.py challenge.mp4
"""
import struct, sys

path = sys.argv[1]
d = open(path, 'rb').read()
i = 0
print(f"{'atom':6} {'size':>10} {'offset':>10}")
while i < len(d):
    size, typ = struct.unpack('>I4s', d[i:i+8])
    if size == 1:                       # 64-bit size
        size = struct.unpack('>Q', d[i+8:i+16])[0]
    note = ''
    if typ in (b'free', b'skip', b'wide') and size > 1024:
        note = '  <-- big padding atom: suspicious, inspect it'
    print(f"{typ.decode('latin1'):6} {size:>10} {i:>10}{note}")
    if size == 0:
        break
    i += size
print(f"file size: {len(d)}")
