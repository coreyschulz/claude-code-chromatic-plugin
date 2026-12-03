---
name: chromatic
description: Make Game Boy Color games for the ModRetro Chromatic and put them on its rewritable Codex cartridge. Sets up the toolchain (GB Studio CLI, GBDK, PyBoy, ModRetro's chromatic-cli), creates GB Studio projects from a description, builds ROMs, runs scripted emulator playtests with screenshots and variable checks, streams a ROM to the handheld, and flashes the cartridge. Use when the user mentions ModRetro, Chromatic, the Codex cartridge, GB Studio, or asks to make, build, playtest or flash a Game Boy game or ROM.
---

# ModRetro Chromatic game development

This skill does what the "ModRetro Chromatic Plugin" does for Codex, using the
same pinned tools: GB Studio 4.3.2's headless compiler, GBDK-2020 4.5.0, PyBoy
2.7.0 for playtests, and ModRetro's own `chromatic-cli` 1.2.1 for the
handheld. Everything is driven by the scripts in `scripts/`; tools install
under `~/.chromatic-dev` (override with `CHROMATIC_HOME`, no spaces).

The scripts are in the `scripts/` folder beside this file. In the commands
below, `$S` stands for `${CLAUDE_SKILL_DIR}/scripts`. That is text to replace,
not a shell variable: write the real absolute path in each command. If the
path above still shows a `${...}` placeholder, use the folder this SKILL.md was
loaded from.

| Script | Purpose |
| --- | --- |
| `scripts/generate.sh [project]` | Run the project's `make_game.py` with `gbs.py` importable |
| `scripts/setup.sh doctor` / `apply [parts]` | Report or install the toolchain |
| `scripts/gbs.py` | Python library that writes a native GB Studio project |
| `scripts/build.sh <project> [out.gbc]` | Compile the project to a ROM |
| `scripts/playtest.py <rom> STEP...` | Scripted headless playtest |
| `scripts/chromatic.mjs info/devices/detect/play/flash/reset` | ROM facts and handheld actions |
| `scripts/updater_flash.py check/probe/write` | Second write route, through the Firmware Updater app's library; `flash` calls it when needed |

## 1. Set up

Run `scripts/setup.sh doctor`. If anything is missing, run
`scripts/setup.sh apply` (all parts) or name the parts: `gbdk`, `cli`,
`emulator`, `device`. The `cli` part clones GB Studio and builds its CLI,
which takes a few minutes; run it in the background and carry on. Needs Node
22+, git, and Python 3.10-3.13. Setup downloads only from GitHub releases
(checksummed), the gb-studio repository at a pinned commit, PyPI and npm.

"Set up the Chromatic plugin" means: run doctor, apply what is missing, then
report what is ready and whether a handheld is visible (`chromatic.mjs
devices`).

There is a fifth, optional part, `updater`, installed only by name
(`setup.sh apply updater`). It is a second way to write the cartridge for
setups where chromatic-cli's write fails, and it needs the Chromatic Firmware
Updater app already installed (macOS on Apple Silicon). Install it when a
flash fails in the `drawing` phase, or up front if the user wants the most
reliable write.

## 2. Make a game

1. Create the project folder under the parent the user named (the parent must
   already exist) and write `make_game.py` in it. Read
   [references/authoring.md](references/authoring.md) first: it has the
   `gbs.py` API, the coordinate rules, the hardware art limits and the engine
   behaviours that are not obvious.
2. Generate and build:
   ```sh
   $S/generate.sh .     # runs make_game.py, which writes the GB Studio project
   $S/build.sh .        # -> build/rom/<Folder>.gbc
   ```
   A build takes about 10 seconds and prints the ROM's title, size, SHA-256
   and cartridge type. A failed build prints the compiler's last lines.
3. Playtest before calling anything done (next section), look at the
   screenshots, fix, rebuild.

Design for a small screen and a D-pad: a title scene, one or two play scenes,
an ending. Keep every piece of game state in a named variable so the playtest
can assert on it. "Select the project" has no meaning outside Codex; the
project is simply the folder, and it opens unchanged in the GB Studio editor.

## 3. Playtest

`build.sh` writes `.sym` and `.globals` files beside the ROM, which let the
playtest read the game's variables, the player's tile and the current scene.

```sh
~/.chromatic-dev/venv/bin/python $S/playtest.py \
  build/rom/Game.gbc --out build/playtest \
  "wait 120" "shot title" "press start" "wait 90" "talk" \
  "walk left 10" "walk up 1" "talk" "expect seeds_carried == 1" "shot after-seed"
```

Steps: `wait N`, `press BTN [TIMES]`, `hold BTN FRAMES`, `walk DIR TILES`,
`talk`, `shot NAME`, `vars`, `expect WHAT OP N`. For a real game put them in a
file and pass `--steps FILE`. Details: `playtest.py --help`.

- Variable names are the `p.var()` names lower-cased with underscores
  (`"Seeds Carried"` is `seeds_carried`). `expect` also takes `x`, `y` (player
  tile) and `scene` (the scene name, same form).
- `walk` reports `blocked after N of M tiles` when something stops the
  player. Walking into an actor is how to face it before `talk`.
- `talk` presses A, then A again only while a dialogue box is open, and
  follows the script until no box has been open for 90 frames.
- Read `build/playtest/sheet.png` (all screenshots in one image) with the Read
  tool and actually look at it. Passing assertions do not show a sprite with
  the wrong look or text hidden behind the dialogue box.

Write one playthrough that reaches the ending and asserts each state change
on the way. Keep it in the project as `playtest.steps`.

An emulator pass shows the game logic works. It is not evidence about real
hardware; say which of the two you tested.

## 4. Put it on the handheld

Read [references/hardware.md](references/hardware.md) before the first
hardware action in a session.

- `chromatic.mjs devices` lists handhelds without touching them.
- `chromatic.mjs play <rom> --seconds 60` runs the ROM on the computer and
  streams it to the handheld's screen and speakers. Nothing is written.
- `chromatic.mjs flash <rom> --confirm-erase` writes the cartridge, reads it
  back, and reboots the handheld into the game.

Rules for flashing:

- Flash only when the user asked for it. Flashing erases the game on the
  cartridge, its saves may be lost, and nothing is backed up. Before the
  first flash to a cartridge in a conversation, make sure the user knows
  that; pass `--confirm-erase` only once they have asked for the write with
  that understood.
- Flash only ROMs built from the user's own project. Do not flash commercial
  games or ROMs of unknown origin.
- Writing needs Developer Mode, which is activated per computer in the
  official Chromatic Firmware Updater app with the code that came in the box.
  The user does that themselves. Do not ask for, type, store or look for the
  activation code.
- If a write fails, do not retry it automatically. Report the error the
  script printed; the cartridge may be partly written.
- A write that fails in the `drawing` phase has erased nothing (seen with an
  Anduril edition handheld on macOS 27). `flash` then switches by itself to
  the updater route if `setup.sh apply updater` has been run, and remembers
  that for next time. If it has not been run, run it and flash again: the
  user's request to flash still covers that. The Firmware Updater app must be
  closed; it is the user's app, so ask before quitting it.
- After a successful flash, tell the user what to check on the handheld
  (boots to the title, controls, sound), and say that you have not seen the
  screen.
