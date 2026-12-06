# Box Office (TryHackMe SideQuest 2): solver kit

Everything needed to reproduce the solution from the raw `challenge.mp4`.
**Flag:** `BCA-BGHCD`

For the story of *why* each step works, read [`WALKTHROUGH.md`](WALKTHROUGH.md).
This file is just how to run things.

## Contents

```
README.md                  this file
WALKTHROUGH.md             full write-up
requirements.txt           python deps (pyte)
scripts/
  01_atoms.py              list MP4 atoms, flag the oversized trailing 'free' atom
  02_extract_patch.py      extract poem + ELF header, patch first 64 bytes -> patched.elf
  03_capture.sh            run patched.elf briefly, capture its terminal output (bounded)
  04_solve.py              rebuild the map from colours, BFS-solve, print flag + moves
  run_all.sh               runs 01-04 in order
```

## Requirements

- Linux (or WSL / the TryHackMe AttackBox). The patched file is an x86-64 Linux ELF.
- Python 3.8+ and `pip install -r requirements.txt` (only `pyte`, a terminal emulator).
- `bash`, `timeout`, `head` (standard coreutils).
- Optional for manual inspection: `ffprobe`, `readelf`, `objdump`.

> **Safety:** step 3 executes a binary extracted from the challenge file. It is tiny
> and only uses `write`/`exit` syscalls (verified by disassembly), but run it in a
> VM, container or the AttackBox, not on your daily machine.

## Quick start

```bash
pip install -r requirements.txt
cd scripts
./run_all.sh /path/to/challenge.mp4
```

Expected tail of the output:

```
winning layouts found: 1
flag   : BCA-BGHCD
moves  : 275  (U/D/L/R = w/s/a/d)
ULLDLLUU...
```

## Step by step

### 1. Find the hidden atom
```bash
python3 scripts/01_atoms.py challenge.mp4
```
Look for the line marked `<-- big padding atom`: a 7,487-byte `free` atom at the end
(offset 9,845,895). Normal padding is a few bytes.

### 2. Extract and patch
```bash
python3 scripts/02_extract_patch.py challenge.mp4 patched.elf
file patched.elf        # ELF 64-bit LSB executable, x86-64, statically linked
```
Prints the poem (the instructions) and the 64-byte ELF header, and writes the video
with its first 64 bytes replaced by that header.

### 3. Capture the program output
```bash
bash scripts/03_capture.sh patched.elf out.bin
```
The program animates forever, so this caps it at 3 seconds / 300 KB, which is
enough for several full frames.

### 4. Solve
```bash
python3 scripts/04_solve.py out.bin
```
Prints the parsed map, the single winning layout, the flag, and the move string.

### 5. (Optional) Play it yourself
Run `./patched.elf` in a real terminal (at least 80x32) and type the moves using
`w a s d` (or arrow keys): `U=w D=s L=a R=d`. `u`/`z` undo, `r` reset, `q` quit.
I did not replay the moves in the real binary myself, so this is the way to verify
it. The flag you submit is the tile row with crate letters covering their tiles.

## How the solver reads the map

The game draws walls and floor as coloured *spaces*, so plain-text tools see nothing.
`04_solve.py` replays the ANSI stream through `pyte` and classifies each cell by
background colour:

| bg colour | meaning |
|-----------|---------|
| `#3a3a46` | wall |
| `#121218` | floor / letter tile |
| `#b07830` | crate (letter = crate name) |
| `#1e222c` | player |

It then runs a push-based BFS. The state is the crate positions plus the player's
reachable region. Goal: all four crates on letter tiles with x positions A<B<C<D.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: pyte` | `pip install pyte` (add `--break-system-packages` on newer Debian/Ubuntu) |
| `Exec format error` | You're not on x86-64 Linux (for example macOS or ARM). Use the AttackBox or a Linux VM |
| `captured 0 bytes` | Binary not executable or wrong arch. Check `file patched.elf` and re-run step 2 |
| Map prints wrong or empty | Re-run step 3. Make sure `out.bin` has at least one full frame (a couple of `ESC[1;1H` sequences) |
| `winning layouts found: 0` | The map was parsed wrong. Check the printed map against the game, and the `GAME_X`/`GAME_Y` constants in `04_solve.py` |
| Hangs in step 3 | It shouldn't (timeout 3). Make sure you used `03_capture.sh` and not `./patched.elf` directly in a pipe |

## Adapting to other variants

If a future room reuses the trick with different coordinates, change only:
- the `free` atom detection in `02_extract_patch.py` (any trailing atom or data after `mdat`),
- `GAME_X` / `GAME_Y` and the colour constants in `04_solve.py`,
- `is_goal()` for the new win condition.
