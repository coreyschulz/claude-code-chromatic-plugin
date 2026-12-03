#!/usr/bin/env python3
"""playthrough.py - play all four routes of Claude Album in the emulator.

    ~/.chromatic-dev/venv/bin/python playthrough.py [--out build/playtest] [--every N] [route ...]

Each route is played from the title to its ending card: A through every text
box, the scripted answer at each choice. It checks the scenes visited, the
choice variables and the ending reached, and saves a screenshot of every scene,
every choice and every expression change it sees, plus one contact sheet per
route. Exit status 1 if any check fails.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import playtest  # noqa: E402  the skill's emulator driver

ROM = Path(__file__).parent / "build" / "rom" / "ClaudeAlbum.gbc"
TEXT_Y, MENU_Y = 96, 112          # top of a text box and of a two-line menu, in pixels

# name: (answers at the three choices, scenes in order, ending)
ROUTES = {
    "departures": ((1, 1, 1), "title prologue festival january platform the_last_train nine_days "
                              "departures epilogue_1 ending_1", 1),
    "leftover_snow": ((2, 1, 2), "title prologue festival january platform the_last_train nine_days "
                                 "epilogue_2 ending_2", 2),
    "a_good_husband": ((1, 2, 1), "title prologue festival january platform three_weeks gate_14 "
                                  "home_3 epilogue_3 ending_3", 3),
    "the_right_thing": ((2, 2, 2), "title prologue festival january platform three_weeks gate_14 "
                                   "home_4 epilogue_4 ending_4", 4),
}


def play(name: str, out: Path, every: int = 7) -> bool:
    answers, scenes, ending = ROUTES[name]
    expected_scenes = scenes.split()
    game = playtest.Game(ROM)
    win = game._address("_win_pos_y")
    shots, visited, answered, boxes = [], [], 0, 0

    def shot(label):
        image = game.pyboy.screen.image.convert("RGB")
        if game.lcd_colors:
            image = image.convert("RGB", playtest.GBC_LCD)
        shots.append((label, image))

    game.tick(150)
    for _ in range(4000):
        scene = game.scene()
        if not visited or visited[-1] != scene:
            visited.append(scene)
            game.tick(100)
            if not game.dialogue_open():
                shot(scene)
            if scene.startswith("ending"):
                break
        y = game.pyboy.memory[win]
        if y == MENU_Y:
            game.tick(30)
            if answers[answered] == 2:
                game.press("down")
            shot(f"choice {answered + 1}")
            game.press("a")
            answered += 1
            game.tick(30)
        elif y == TEXT_Y:
            game.tick(45)
            if boxes % every == 0:
                shot(f"{scene} {boxes}")
            game.press("a")
            boxes += 1
        elif scene == "title":
            game.press("start")
            game.tick(20)
        else:
            game.tick(10)

    ok = True

    def check(label, actual, expected):
        nonlocal ok
        passed = actual == expected
        ok &= passed
        print(f"  {'PASS' if passed else 'FAIL'}  {label}: {actual!r}" + ("" if passed else f" (expected {expected!r})"))

    print(f"{name}: {boxes} text boxes, {game.frame} frames")
    check("scenes", visited, expected_scenes)
    check("ending", game.variable("ending"), ending)
    check("confession", game.variable("confession"), answers[0])
    check("platform", game.variable("platform"), answers[1])
    check("final_choice", game.variable("final_choice"), answers[2])
    # The ending card returns to the title and clears the route.
    game.tick(120)
    game.press("start")
    game.tick(240)
    check("back at", game.scene(), "title")
    check("ending cleared", game.variable("ending"), 0)
    out.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(shots), 24):
        playtest.contact_sheet(shots[start:start + 24], out / f"{name}-{start // 24 + 1}.png")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("routes", nargs="*", default=list(ROUTES))
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "build" / "playtest")
    parser.add_argument("--every", type=int, default=7, help="photograph every Nth text box")
    args = parser.parse_args()
    results = [play(route, args.out, args.every) for route in args.routes]
    print("PASSED" if all(results) else "FAILED", f"{sum(results)} of {len(results)} routes")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
