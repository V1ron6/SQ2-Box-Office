# TryHackMe SideQuest 2: Box Office (File Forensics, 30 pts)

**Flag:** `BCA-BGHCD`
**Question:** *What code was the Yeti hiding in his tape?*
**Flag format:** `ABC-DEFGH` (three letters, a hyphen, five letters)

---

## TL;DR

1. The MP4 has a hidden poem and an ELF executable appended in a trailing `free` atom.
2. The poem tells you to overwrite the first 64 bytes of the video with the ELF header (also in the trailer).
3. The patched file is a runnable Linux binary: a terminal Sokoban puzzle.
4. Solve the puzzle. The row of letter tiles, with the crates' letters covering the tiles they sit on, spells the flag.

---

## 1. Recon

```bash
file challenge.mp4
ffprobe -hide_banner challenge.mp4
```

- Container: MP4 (`isom`), H.264 1920x1080 plus AAC audio, 46 s, size 9,853,382 bytes.
- No subtitle or data streams, and no useful metadata. `strings | grep` for flag-shaped text finds nothing.

The video is only a Yeti face animation. The payload is in the container structure, not the frames.

## 2. Walk the MP4 atoms

CyberChef can't help here. A tiny parser lists the top-level boxes:

```python
import struct
d = open('challenge.mp4','rb').read()
i = 0
while i < len(d):
    size, typ = struct.unpack('>I4s', d[i:i+8])
    print(typ, size, i)
    i += size
```

| Atom | Size | Offset |
|------|------|--------|
| `ftyp` | 32 | 0 |
| `moov` | 36,417 | 32 |
| `free` | 8 | 36,449 |
| `mdat` | 9,809,438 | 36,457 |
| **`free`** | **7,487** | **9,845,895** |

The last `free` atom is 7,487 bytes, which is far too big for padding. Players ignore `free` atoms, so it's a good hiding place.

## 3. The poem and the ELF header

The start of the trailing `free` atom is plain text:

```
A video I leave for the fools who ascend,
but films become fangs when the first bytes you bend.
Strike the head from the reel, sixty-four runes overwrite,
and the elf beneath wakes to greet you tonight.
```

How to read it:

| Line | Meaning |
|------|---------|
| "films become fangs when the first bytes you bend" | Change the first bytes of the video |
| "strike the head from the reel, **sixty-four** runes overwrite" | Overwrite the first **64 bytes** |
| "the **elf** beneath wakes" | The result is an **ELF** executable |

Right after the poem is a 128-character hex string that starts with `7f454c46`, the ELF magic. Decoded, it is exactly 64 bytes, the size of an ELF64 header. The rest of the atom is the code and data that the header's program header points at (`e_phoff` = 9,846,238, inside the trailer).

## 4. Patch the head

```python
d = bytearray(open('challenge.mp4','rb').read())
trailer = bytes(d[9845895+8:])
i = trailer.index(b'7f45')
d[:64] = bytes.fromhex(trailer[i:i+128].decode())
open('patched.elf','wb').write(d)
```

```bash
chmod +x patched.elf
file patched.elf
readelf -h -l patched.elf
```

```
ELF 64-bit LSB executable, x86-64, statically linked, no section header
Entry point: 0xd63e16        1 LOAD segment (R E) covering the whole file
```

The entry point is inside the old `free` atom. It's a small static program that uses only the `write` and `exit` syscalls, and it prints ANSI escape sequences. Disassembling it shows an XOR-decoded table at `0x965176`, which is the level data.

## 5. Run it

Run it only in a throwaway sandbox. It's tiny, but it's still unknown code.

```bash
./patched.elf
```

You get an animated title and a Sokoban puzzle in the terminal:

```
##BCD#FGHIJ#      <- letter tiles (the '#' between D and F is a wall)
#..#......##
#.B.C#D##A.#      <- crates B, C, D, A
#.#........#
#...#@.#####      <- you (@)
```

The on-screen instructions:

> To get the flag, push crates A B C D onto letter tiles.
> Their final positions must ascend from left to right.
> For example, the flag could read: `ACB  FCHDJ`

So:

- All four crates must end up on the tile row.
- Their x-positions must satisfy A < B < C < D.
- The flag is the tile row read left to right, with each crate's letter replacing the tile it covers. The wall gap is the hyphen (3 letters, gap, 5 letters).

## 6. Solving the puzzle

Walls and floor are drawn only as background colors (`#3a3a46` is wall, `#121218` is floor, `#b07830` is a crate). Stripping color codes makes the map disappear, so I rendered the ANSI stream through a terminal emulator (`pyte`) and read the cell colors to rebuild the grid.

A push-based BFS then solves it. The state is the crate positions plus the player's reachable region, and the goal is all four crates on tiles with ascending x. **Exactly one goal state exists:**

| Tile | B | C | D | wall | F | G | H | I | J |
|------|---|---|---|------|---|---|---|---|---|
| Final row | B | C | **A** | - | **B** | G | H | **C** | **D** |

- Crate A on tile `D`
- Crate B on tile `F`
- Crate C on tile `I`
- Crate D on tile `J`

Positions are A (x=37) < B (x=39) < C (x=42) < D (x=43), so the order is ascending.

The 275-move solution (`w a s d` = `U L D R`):

```
ULLDLLUUURURRDRRRRRDRDLLRUULLLLLULLDLDRLDDRRURRRUDLLLDLLUUURURRDRRURRDRDDLLRRUUULLLDLLULLDDLDDRRURRDRURRRUUULLLDRURRDDDLLLUDRRRUUULLDLDDLLLDLLUUURURRDDUULLDDLDDRRURRDRURRRUUULLDLLRURRRDDDLLLLLUURRRRLLLLDDRRUDLLUURRDDLLLDLLUURRDRRRUULLDLDRRDRUUURLDDRRRUUDDLLLUURRURLDLLDDRRRUU
```

You could also play it by hand. The solver is just faster.

## 7. Flag

Reading the final tile row:

```
B C A - B G H C D   ->   BCA-BGHCD
```

**`BCA-BGHCD`**

---

## Takeaways

- Check the MP4 atom layout. A big trailing `free` or `skip` atom, or anything after `mdat`, is a classic hiding spot.
- Read riddles literally. "Sixty-four runes" means 64 bytes, and "elf" means an ELF header.
- A magic-number swap (restoring a header that was removed or replaced) is a standard way to hide a second file type inside a first.
- Colors can carry data. Strip ANSI codes and you lose the map. A terminal emulator (`pyte`) gives you the real screen.
- Run unknown binaries only in a sandbox. Disassemble first (`objdump -D -b binary -mi386:x86-64`) to see what syscalls it makes.

## Tools used

`ffprobe`, `strings`, Python (struct parsing, `pyte`), `readelf`, `objdump`, a BFS solver.
