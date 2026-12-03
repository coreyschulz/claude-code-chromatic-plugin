#!/usr/bin/env python3
"""Scripted, headless playtest of a Game Boy ROM in PyBoy.

    ~/.chromatic-dev/venv/bin/python playtest.py ROM [--out DIR] STEP [STEP ...]
    ~/.chromatic-dev/venv/bin/python playtest.py ROM --steps FILE

A STEP is one quoted argument (or one line of FILE; '#' starts a comment):

    wait N              run N frames (60 per second)
    press BTN [TIMES]   tap a button: a b start select up down left right
    hold BTN FRAMES     keep a button down for FRAMES frames
    walk DIR TILES      hold a direction until the player has moved TILES 8px
                        tiles; reports "blocked" if the player stops early
    talk [SETTLE]       press A to interact, then keep pressing A through every
                        dialogue box until none has been open for SETTLE
                        frames (default 90)
    shot NAME           save a screenshot as NAME.png
    vars                print every game variable
    expect WHAT OP N    fail unless the comparison holds. WHAT is a variable
                        name, x, y (player tile) or scene; OP is == != < <= > >=

After every step the player tile, scene and frame count are logged. Variables,
position and scene need the .sym/.globals files that build.sh writes next to
the ROM. Exit status is 1 if any expect fails or a step is invalid.
"""
import argparse
import operator
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from pyboy import PyBoy

BUTTONS = {"a", "b", "start", "select", "up", "down", "left", "right"}
OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge}
WINDOW_CLOSED_Y = 144
# The emulator outputs the raw colour values a game sets. A Game Boy Color
# screen shows them muted; this is GB Studio's model of that screen, so
# screenshots look like the handheld rather than oversaturated.
GBC_LCD = (13 / 16, 2 / 16, 1 / 16, 0,
           0, 3 / 4, 1 / 4, 0,
           3 / 16, 2 / 16, 11 / 16, 0)


class Game:
    def __init__(self, rom: Path, lcd_colors: bool = True):
        self.pyboy = PyBoy(str(rom), window="null", sound_emulated=False)
        self.lcd_colors = lcd_colors
        self.frame = 0
        self.symbols: dict[str, tuple[int, int]] = {}
        self.scenes: dict[tuple[int, int], str] = {}
        self.variables: dict[str, int] = {}
        sym = rom.with_suffix(".sym")
        if sym.exists():
            for line in sym.read_text().splitlines():
                match = re.match(r"^([0-9A-Fa-f]{2}):([0-9A-Fa-f]{4}) (\S+)$", line)
                if not match:
                    continue
                bank, address, name = int(match[1], 16), int(match[2], 16), match[3]
                self.symbols[name] = (bank, address)
                if name.startswith("_scene_") and not name.startswith("_scene_stack"):
                    # Several symbols share the prefix; the scene itself has the shortest name.
                    current = self.scenes.get((bank, address))
                    if current is None or len(name) < len(current):
                        self.scenes[(bank, address)] = name[len("_scene_"):]
        globals_file = rom.with_suffix(".globals")
        if globals_file.exists():
            for line in globals_file.read_text().splitlines():
                match = re.match(r"^VAR_(\w+)\s*=\s*(\d+)", line)
                if match:
                    self.variables[match[1].lower()] = int(match[2])

    # -- memory ------------------------------------------------------------
    def _address(self, symbol: str) -> int | None:
        entry = self.symbols.get(symbol)
        return entry[1] if entry else None

    def _word(self, address: int) -> int:
        return self.pyboy.memory[address] | (self.pyboy.memory[address + 1] << 8)

    def variable(self, name: str) -> int | None:
        base, index = self._address("_script_memory"), self.variables.get(name.lower())
        if base is None or index is None:
            return None
        value = self._word(base + index * 2)
        return value - 0x10000 if value & 0x8000 else value

    def player(self) -> tuple[int, int] | None:
        base = self._address("_actors")
        if base is None:
            return None
        # actor_t: flags (1 byte), then pos.x and pos.y in 1/32 pixel units.
        return (self._word(base + 1) >> 8, self._word(base + 3) >> 8)

    def scene(self) -> str | None:
        base = self._address("_current_scene")
        if base is None:
            return None
        return self.scenes.get((self.pyboy.memory[base], self._word(base + 1)), "?")

    def dialogue_open(self) -> bool:
        base = self._address("_win_pos_y")
        return base is not None and self.pyboy.memory[base] < WINDOW_CLOSED_Y

    # -- input -------------------------------------------------------------
    def tick(self, frames: int = 1) -> None:
        for _ in range(frames):
            self.pyboy.tick(1, True)
        self.frame += frames

    def press(self, button: str, times: int = 1) -> None:
        for _ in range(times):
            self.pyboy.button_press(button)
            self.tick(4)
            self.pyboy.button_release(button)
            self.tick(14)

    def hold(self, button: str, frames: int) -> None:
        self.pyboy.button_press(button)
        self.tick(frames)
        self.pyboy.button_release(button)
        self.tick(2)

    def walk(self, direction: str, tiles: int) -> str:
        start = self.player()
        if start is None:
            raise ValueError("walk needs the .sym file from build.sh")
        axis = 0 if direction in ("left", "right") else 1
        last, still = start, 0
        self.pyboy.button_press(direction)
        try:
            while abs(self.player()[axis] - start[axis]) < tiles:
                self.tick(1)
                now = self.player()
                still = still + 1 if now == last else 0
                last = now
                if still > 45:
                    moved = abs(now[axis] - start[axis])
                    return f"blocked after {moved} of {tiles} tiles"
        finally:
            self.pyboy.button_release(direction)
            self.tick(10)
        return f"moved {tiles} tiles"

    def talk(self, settle: int = 90) -> str:
        """Press A to start an interaction, then A again only while a dialogue
        box is open. Finishes once no box has been open for `settle` frames, so
        a script that pauses between two boxes (a sound, a shake) is followed
        to its end, and A is never pressed on a closed box (which would start
        the interaction again)."""
        self.press("a")
        presses, closed = 1, 0
        while closed < settle and presses < 80:
            if self.dialogue_open():
                closed = 0
                self.press("a")
                presses += 1
                self.tick(10)
            else:
                self.tick(1)
                closed += 1
        return f"{presses} presses, dialogue {'still open' if self.dialogue_open() else 'closed'}"

    def state(self) -> str:
        parts = [f"frame {self.frame}"]
        if (scene := self.scene()) is not None:
            parts.append(f"scene {scene}")
        if (player := self.player()) is not None:
            parts.append(f"player ({player[0]},{player[1]})")
        if self.dialogue_open():
            parts.append("dialogue open")
        return ", ".join(parts)


def run_step(game: Game, step: str, out: Path, shots: list) -> bool:
    words = step.split()
    command, rest = words[0], words[1:]
    note = ""
    if command == "wait":
        game.tick(int(rest[0]))
    elif command == "press":
        if rest[0] not in BUTTONS:
            raise ValueError(f"unknown button {rest[0]!r}")
        game.press(rest[0], int(rest[1]) if len(rest) > 1 else 1)
    elif command == "hold":
        if rest[0] not in BUTTONS:
            raise ValueError(f"unknown button {rest[0]!r}")
        game.hold(rest[0], int(rest[1]))
    elif command == "walk":
        note = game.walk(rest[0], int(rest[1]))
    elif command == "talk":
        note = game.talk(int(rest[0])) if rest else game.talk()
    elif command == "shot":
        image = game.pyboy.screen.image.convert("RGB")
        if game.lcd_colors:
            image = image.convert("RGB", GBC_LCD)
        path = out / f"{rest[0]}.png"
        image.resize((320, 288), Image.NEAREST).save(path)
        shots.append((rest[0], image))
        note = str(path)
    elif command == "vars":
        note = ", ".join(f"{name}={game.variable(name)}" for name in game.variables) or "no variables found"
    elif command == "expect":
        what, op, expected = rest[0], rest[1], " ".join(rest[2:])
        if what == "scene":
            actual, expected_value = game.scene(), expected
        elif what in ("x", "y"):
            position = game.player()
            actual = None if position is None else position[0 if what == "x" else 1]
            expected_value = int(expected)
        else:
            actual, expected_value = game.variable(what), int(expected)
        if actual is None:
            raise ValueError(f"cannot read {what!r} (missing .sym/.globals, or unknown variable)")
        passed = OPS[op](actual, expected_value)
        print(f"{'PASS' if passed else 'FAIL'}  {step}  (actual {actual})")
        return passed
    else:
        raise ValueError(f"unknown step {command!r}")
    print(f"ok    {step:<24} {note + ' | ' if note else ''}{game.state()}")
    return True


def contact_sheet(shots: list, path: Path) -> None:
    columns = min(4, len(shots))
    rows = (len(shots) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * 168, rows * 164), "#202020")
    draw = ImageDraw.Draw(sheet)
    for index, (name, image) in enumerate(shots):
        x, y = (index % columns) * 168 + 4, (index // columns) * 164 + 4
        sheet.paste(image, (x, y))
        draw.text((x, y + 146), name[:26], fill="#ffffff")
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rom", type=Path)
    parser.add_argument("steps", nargs="*")
    parser.add_argument("--steps", dest="steps_file", type=Path)
    parser.add_argument("--out", type=Path, default=Path("playtest"))
    parser.add_argument("--raw-colors", action="store_true",
                        help="save screenshots with raw emulator colours instead of the handheld's look")
    args = parser.parse_args()

    steps = list(args.steps)
    if args.steps_file:
        steps += args.steps_file.read_text().splitlines()
    steps = [s.split("#")[0].strip() for s in steps]
    steps = [s for s in steps if s]
    if not steps:
        parser.error("no steps given")

    args.out.mkdir(parents=True, exist_ok=True)
    game = Game(args.rom.resolve(), lcd_colors=not args.raw_colors)
    shots: list = []
    failures = 0
    try:
        for step in steps:
            try:
                if not run_step(game, step, args.out, shots):
                    failures += 1
            except (ValueError, IndexError, KeyError) as error:
                print(f"ERROR {step}: {error}")
                failures += 1
                break
    finally:
        game.pyboy.stop(save=False)
    if shots:
        contact_sheet(shots, args.out / "sheet.png")
        print(f"contact sheet: {args.out / 'sheet.png'}")
    print(f"{'FAILED' if failures else 'PASSED'}: {len(steps)} steps, {failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
