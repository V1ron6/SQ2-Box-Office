#!/usr/bin/env python3
"""Step 4: rebuild the puzzle from the captured ANSI stream and solve it.

The game draws walls/floor only as BACKGROUND COLOURS, so stripping colour codes
loses the map. We replay the stream through a terminal emulator (pyte) and read
each cell's bg colour:
    #3a3a46 wall      #121218 floor/tile      #b07830 crate      #1e222c player

Goal (from the on-screen instructions): push crates A,B,C,D onto letter tiles
so their x positions ascend A<B<C<D. The flag is the tile row with each crate's
letter replacing the tile it covers (wall gap = hyphen).

Usage: python3 04_solve.py out.bin
Needs: pip install pyte
"""
import sys
from collections import deque
import pyte

WALL, FLOOR, CRATE, PLAYER = '3a3a46', '121218', 'b07830', '1e222c'
GAME_X, GAME_Y = range(32, 45), range(11, 18)       # screen box holding the map

data = open(sys.argv[1], 'rb').read()
# feed only the first full frame (up to the 2nd cursor-home)
a = data.find(b'\x1b[1;1H', 10)
b = data.find(b'\x1b[1;1H', a + 10)
scr = pyte.Screen(80, 32)
pyte.ByteStream(scr).feed(data[:b])

floor, tiles, crates, player = set(), {}, {}, None
for y in GAME_Y:
    for x in GAME_X:
        c = scr.buffer[y][x]
        if c.bg == 'default' or c.bg == WALL:
            continue
        floor.add((x, y))
        if c.bg == CRATE:
            crates[c.data] = (x, y)
        elif c.bg == PLAYER:
            player = (x, y)
        elif c.data.strip():
            tiles[(x, y)] = c.data

names = sorted(crates)                       # ['A','B','C','D']
tile_row = min(y for _, y in tiles)
xs = sorted(x for x, _ in floor | set(tiles))
print("map:")
for y in GAME_Y:
    print(''.join('@' if (x, y) == player else
                  next((n for n, p in crates.items() if p == (x, y)), tiles.get((x, y), '.' if (x, y) in floor else '#'))
                  for x in GAME_X))

DIRS = [(0, -1, 'U'), (0, 1, 'D'), (-1, 0, 'L'), (1, 0, 'R')]

def reach(p, cs):
    seen = {p: None}; q = deque([p]); blocked = set(cs)
    while q:
        u = q.popleft()
        for dx, dy, m in DIRS:
            n = (u[0] + dx, u[1] + dy)
            if n in floor and n not in blocked and n not in seen:
                seen[n] = (u, m); q.append(n)
    return seen

def walk(r, p):
    out = []
    while r[p]:
        p, m = r[p]; out.append(m)
    return ''.join(reversed(out))

def is_goal(cs):
    return all(c in tiles for c in cs) and all(cs[i][0] < cs[i+1][0] for i in range(len(cs) - 1))

def canon(p, cs):                            # state = crates + player region
    r = reach(p, cs); return (min(r), cs), r

cs0 = tuple(crates[n] for n in names)
k0, _ = canon(player, cs0)
parent = {k0: None}
queue = deque([(player, cs0)])
goals = []
while queue:                                 # BFS over crate pushes
    p, cs = queue.popleft()
    k, r = canon(p, cs)
    if is_goal(cs):
        goals.append((k, cs)); continue
    for j, c in enumerate(cs):
        for dx, dy, m in DIRS:
            stand, dest = (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)
            if stand not in r or dest not in floor or dest in cs:
                continue
            ncs = cs[:j] + (dest,) + cs[j+1:]
            nk, _ = canon(c, ncs)
            if nk not in parent:
                parent[nk] = (k, p, cs, stand, m)
                queue.append((c, ncs))

print(f"\nwinning layouts found: {len(goals)}")
for k, cs in goals:
    chain = []
    while parent[k]:
        chain.append(parent[k]); k = parent[k][0]
    chain.reverse()
    moves = ''
    for _, p0, cs0_, stand, m in chain:
        moves += walk(reach(p0, cs0_), stand) + m
    row = ''
    for x in range(min(x for x, _ in tiles), max(x for x, _ in tiles) + 1):
        pos = (x, tile_row)
        row += next((n for n, c in zip(names, cs) if c == pos), tiles.get(pos, '-'))
    print(f"flag   : {row}")
    print(f"moves  : {len(moves)}  (U/D/L/R = w/s/a/d)")
    print(moves)
