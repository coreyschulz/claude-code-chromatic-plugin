#!/usr/bin/env python3
"""Moon Garden - generator for the GB Studio project in this folder.

Claude, the gardener, finds three moon seeds, plants them in the soil beds,
and the moon gate opens.

With S = the skill's scripts folder (../../scripts from here):

    $S/generate.sh .     # run this file: rewrite the GB Studio project files
    $S/build.sh .        # build build/rom/MoonGarden.gbc
"""
import random
from pathlib import Path

import gbs  # the skill's authoring library; generate.sh puts it on the path
from gbs import (actor_deactivate, actor_set_frame, await_input, camera_shake, dec, eq, ev, gt,
                 if_, inc, set_var, sfx, switch_scene, text, wait)
from PIL import Image, ImageDraw

p = gbs.Project(Path(__file__).parent, name="Moon Garden", author="Claude", color_mode="color")

# ---------------------------------------------------------------- colours --
GRASS_D, GRASS, GRASS_L = "#183828", "#285838", "#407848"
HEDGE_D = "#102018"
WHITE, GOLD = "#f8f8e8", "#f8d870"
STONE_D, STONE, STONE_L, STONE_W = "#282038", "#484060", "#7870a0", "#b8b0d8"
WATER_D, WATER, WATER_L, WATER_W = "#182858", "#3050a0", "#5888d8", "#a8d0f8"
SKY, SKY_L = "#101838", "#182858"
CLAY, INK = "#d87850", "#201820"


def tile(base: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (16, 16), base)
    return image, ImageDraw.Draw(image)


def speckle(draw, color, count, seed):
    rng = random.Random(seed)
    for _ in range(count):
        draw.point((rng.randrange(16), rng.randrange(16)), fill=color)


def grass_tile(seed=1):
    image, d = tile(GRASS)
    speckle(d, GRASS_D, 7, seed)
    speckle(d, GRASS_L, 5, seed + 100)
    return image


def flowers_tile():
    image = grass_tile(2)
    d = ImageDraw.Draw(image)
    for x, y in ((3, 4), (11, 2), (7, 10), (13, 12)):
        d.point([(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], fill=WHITE)
        d.point((x, y), fill=GRASS_L)
    return image


def tuft_tile():
    image = grass_tile(3)
    d = ImageDraw.Draw(image)
    for x, y in ((4, 9), (11, 13)):
        d.line([(x, y), (x - 2, y - 4)], fill=GRASS_L)
        d.line([(x, y), (x, y - 5)], fill=GRASS_L)
        d.line([(x, y), (x + 2, y - 4)], fill=GRASS_L)
        d.point((x, y + 1), fill=GRASS_D)
    return image


def moonflower_tile():
    """Decorative bloom inside the walled court."""
    image, d = tile(GRASS)
    speckle(d, GRASS_D, 6, 9)
    for cx, cy in ((4, 5), (11, 11)):
        d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=WHITE)
        d.rectangle((cx - 1, cy - 1, cx + 1, cy + 1), fill=GOLD)
        d.point([(cx - 3, cy - 3), (cx + 3, cy - 3), (cx - 3, cy + 3), (cx + 3, cy + 3)], fill=GRASS)
    return image


def hedge_tile():
    image, d = tile(GRASS_D)
    for y in range(0, 16, 4):
        for x in range(0, 16, 4):
            ox = 2 if (y // 4) % 2 else 0
            d.point([((x + ox) % 16, y), ((x + ox + 1) % 16, y)], fill=GRASS_L)
            d.point([((x + ox) % 16, y + 1)], fill=GRASS)
            d.point([((x + ox + 2) % 16, y + 2)], fill=HEDGE_D)
    d.line([(0, 15), (15, 15)], fill=HEDGE_D)
    d.line([(0, 0), (0, 15)], fill=HEDGE_D)
    return image


def path_tile():
    image, d = tile(STONE_L)
    for row in range(2):
        for col in range(-1, 2):
            x0 = col * 8 + (4 if row else 0)
            y0 = row * 8
            d.rectangle((x0, y0, x0 + 7, y0 + 7), outline=STONE)
            d.line([(x0 + 1, y0 + 1), (x0 + 6, y0 + 1)], fill=STONE_W)
    return image


def wall_tile():
    image, d = tile(STONE)
    d.rectangle((0, 0, 15, 2), fill=STONE_L)
    d.line([(0, 0), (15, 0)], fill=STONE_W)
    for row, y0 in enumerate((3, 9)):
        for col in range(-1, 3):
            x0 = col * 8 + (4 if row else 0)
            d.rectangle((x0, y0, x0 + 7, y0 + 5), outline=STONE_D)
            d.line([(x0 + 1, y0 + 1), (x0 + 6, y0 + 1)], fill=STONE_L)
    d.line([(0, 15), (15, 15)], fill=STONE_D)
    return image


def water_tile():
    image, d = tile(WATER)
    for x, y in ((1, 3), (9, 6), (4, 11), (12, 14)):
        d.line([(x, y), (x + 3, y)], fill=WATER_L)
        d.point((x + 4, y + 1), fill=WATER_D)
    d.point([(6, 2), (13, 10)], fill=WATER_W)
    return image


TILES = {
    "g": grass_tile(), "f": flowers_tile(), "t": tuft_tile(), "F": moonflower_tile(),
    "h": hedge_tile(), "p": path_tile(), "s": wall_tile(), "w": water_tile(),
}
SOLID = "hsw"

# One character = one 16x16 cell. The gate actor stands in the wall gap (col 9, row 3).
GARDEN = [
    "hhhhhhhhhhhhhhhhhhhh",
    "hFfFfFffgpgffFfFfFfh",
    "hfFfFfffgpgfffFfFfFh",
    "ssssssssspssssssssss",
    "hgggtgggppppgggggtgh",
    "hgfggggggpgggggggggh",
    "hggghhhggpgggggggfgh",
    "hgtghwhggpppppppgggh",
    "hggghhhggpgtgggpgtgh",
    "hfgggggggpgghhhpgggh",
    "hgggpppppppghwhpggfh",
    "hgtgpgggfgpghhhpgggh",
    "hgggpgwwggpggggpptgh",
    "hgfgpgwwgtpgfggggggh",
    "hgggggggggpggggtgggh",
    "hhhhhhhhhhhhhhhhhhhh",
]


def cell(cx: int, cy: int) -> tuple[int, int]:
    """Actor tile position for a 16x16 map cell."""
    return cx * 2, cy * 2 + 1


# ---------------------------------------------------------------- sprites --
def claude(eyes, arm_left, arm_right, step):
    """The Claude Code critter: a wide clay body, two dark eyes, stub arms, four legs."""
    rows = [["."] * 16 for _ in range(16)]
    top = 5 if step else 6
    for y in range(top, top + 8):
        for x in range(2, 14):
            rows[y][x] = "2"
    for x in eyes:
        rows[top + 2][x] = rows[top + 3][x] = "3"
    for y in (top + 4, top + 5):
        if arm_left:
            rows[y][0] = rows[y][1] = "2"
        if arm_right:
            rows[y][14] = rows[y][15] = "2"
    for x in (2, 4, 11, 13):
        rows[top + 8][x] = "2"
        if not step or x in (2, 11):
            rows[top + 9][x] = "2"
    return gbs.sprite(["".join(r) for r in rows])


claude_sheet = gbs.sheet(
    claude((4, 11), True, True, False), claude((4, 11), True, True, True),   # facing down
    claude((), True, True, False), claude((), True, True, True),             # facing up
    claude((11,), False, True, False), claude((11,), False, True, True),     # facing right
)

seed_art = gbs.sprite([
    "................",
    "................",
    "....1.....1.....",
    "................",
    ".......33.......",
    "......3113......",
    ".....312213.....",
    ".....312223.....",
    "....31222223....",
    "....31222223....",
    "....32222223....",
    ".....322223.....",
    "......3333......",
    "..1..........1..",
    "................",
    "................",
])

bed_art = gbs.sprite([
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "....33333333....",
    "..332222222233..",
    ".32221222212223.",
    ".32222222222223.",
    "3222212222122223",
    "3222222222222223",
    ".33222222222233.",
    "...3333333333...",
])

bloom_art = gbs.sprite([
    "......1111......",
    ".....111111.....",
    "....11133111....",
    "....11133111....",
    ".....111111.....",
    "......1111......",
    ".......22.......",
    "..22...22...22..",
    "..222..22..222..",
    "...222.22.222...",
    "....22222222....",
    "......2222......",
    "...3333333333...",
    "..333333333333..",
    ".33333333333333.",
    "................",
])

gate_art = gbs.sprite([
    "3333333333333333",
    "3211111111111123",
    "3212222222222123",
    "3333333333333333",
    "3213213213213213",
    "3213213213213213",
    "3213213213213213",
    "3213213113213213",
    "3213213113213213",
    "3213213213213213",
    "3213213213213213",
    "3213213213213213",
    "3333333333333333",
    "3212222222222123",
    "3211111111111123",
    "3333333333333333",
])

sign_art = gbs.sprite([
    "................",
    "................",
    ".33333333333333.",
    ".31111111111113.",
    ".31333133313313.",
    ".31111111111113.",
    ".31331333133113.",
    ".31111111111113.",
    ".33333333333333.",
    ".......33.......",
    ".......33.......",
    ".......33.......",
    ".......33.......",
    "......3333......",
    "................",
    "................",
])

# Sprite palettes: lightest, mid, (never shown), darkest.
p.sprite_palettes(
    p.palette("Claude", ["#f8c8a8", CLAY, CLAY, INK]),
    p.palette("Seed", ["#f8f8d0", "#e8c050", "#e8c050", "#584018"]),
    p.palette("Soil", ["#a87848", "#704828", "#704828", "#301808"]),
    p.palette("Bloom", ["#f8f8f8", "#78d868", "#78d868", "#402810"]),
    p.palette("Moonstone", [STONE_W, STONE_L, STONE_L, STONE_D]),
)
p.ui_palette(p.palette("Night UI", ["#f8f8e8", "#a8b0e0", "#484880", "#101838"]))

claude_sprite = p.sprite("Claude", claude_sheet, "actor_animated", palette_slot=0)
seed_sprite = p.sprite("Moon Seed", seed_art, "static", palette_slot=1)
# One sheet with two looks: frame 0 is bare soil, frame 1 is the moonflower.
bed_sprite = p.sprite("Soil Bed", gbs.sheet(bed_art, bloom_art), gbs.frames_layout(2), palette_slot=[2, 3])
gate_sprite = p.sprite("Moon Gate", gate_art, "static", palette_slot=4)
sign_sprite = p.sprite("Sign", sign_art, "static", palette_slot=4)
p.player_sprite(claude_sprite)

# ------------------------------------------------------------ backgrounds --
def night_sky(moon_at=(118, 14), radius=17) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (160, 144), SKY)
    d = ImageDraw.Draw(image)
    rng = random.Random(7)
    for _ in range(26):
        d.point((rng.randrange(160), rng.randrange(88)), fill=WHITE)
    x, y = moon_at
    d.ellipse((x, y, x + radius * 2, y + radius * 2), fill=WHITE)
    for cx, cy, r in ((x + 9, y + 10, 3), (x + 21, y + 19, 4), (x + 12, y + 24, 2)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=STONE_W)
    return image, d


def stamp_claude(image: Image.Image, x: int, y: int, scale: int) -> None:
    """Draw the critter straight onto a background."""
    art = claude((4, 11), True, True, False)
    colors = {gbs._rgb(gbs.SPRITE_COLORS["2"]): gbs._rgb(CLAY), gbs._rgb(gbs.SPRITE_COLORS["3"]): gbs._rgb(INK)}
    for py in range(16):
        for px in range(16):
            color = colors.get(art.getpixel((px, py)))
            if color:
                for sy in range(scale):
                    for sx in range(scale):
                        image.putpixel((x + px * scale + sx, y + py * scale + sy), color)


title, d = night_sky()
d.rectangle((0, 112, 159, 143), fill=GRASS_D)
d.rectangle((0, 112, 159, 113), fill=GRASS)
stamp_claude(title, 64, 80, 2)
gbs.draw_text(title, "MOON", 2, 3, WHITE, scale=2)
gbs.draw_text(title, "GARDEN", 2, 6, GOLD, scale=2)
gbs.draw_text(title, "PRESS START", 4, 15, WHITE)
title_bg = p.background("Title", title)

ending, d = night_sky(moon_at=(62, 6), radius=18)
d.rectangle((0, 72, 159, 143), fill=GRASS)
d.rectangle((0, 72, 159, 73), fill=GRASS_L)
rng = random.Random(3)
for _ in range(34):
    fx, fy = rng.randrange(1, 19) * 8 + 4, rng.randrange(10, 18) * 8 + 4
    if 60 <= fx <= 100 and fy <= 100:
        continue                      # keep a clearing where Claude stands
    d.ellipse((fx - 3, fy - 3, fx + 3, fy + 3), fill=WHITE)
    d.rectangle((fx - 1, fy - 1, fx + 1, fy + 1), fill=GOLD)
ending_bg = p.background("Ending", ending)

garden_bg = p.background("Garden", gbs.tilemap(GARDEN, TILES))

# ------------------------------------------------------------------ logic --
seeds = p.var("Seeds Carried")
planted = p.var("Seeds Planted")
gate_open = p.var("Gate Open")
intro_seen = p.var("Intro Seen")
found = [p.var(f"Found Seed {n}") for n in (1, 2, 3)]
grown = [p.var(f"Bed {n} Planted") for n in (1, 2, 3)]

SEED_CELLS = [(2, 5), (5, 13), (18, 13)]
BED_CELLS = [(12, 5), (14, 5), (16, 5)]
GATE_CELL = (9, 3)
START = cell(10, 14)

garden = p.scene(
    "Garden", garden_bg, collisions=gbs.collisions_from(GARDEN, SOLID, cell=2),
    # Scene state is rebuilt from variables every time the scene loads.
    script=[
        *[if_(eq(found[i], 1), [actor_deactivate(p.actor_id("Garden", f"Seed {i + 1}"))]) for i in range(3)],
        *[if_(eq(grown[i], 1), [actor_set_frame(1, p.actor_id("Garden", f"Bed {i + 1}"))]) for i in range(3)],
        if_(eq(gate_open, 1), [actor_deactivate(p.actor_id("Garden", "Moon Gate"))]),
        if_(eq(intro_seen, 0), [
            set_var(intro_seen, 1),
            text("The moon gate is sealed tonight.",
                 "Find three moon seeds and plant them in the soil beds."),
        ]),
    ],
)

for i, (cx, cy) in enumerate(SEED_CELLS):
    garden.actor(f"Seed {i + 1}", *cell(cx, cy), seed_sprite, script=[
        set_var(found[i], 1),
        inc(seeds),
        sfx("beep", pitch=7),
        actor_deactivate(),
        text(f"Claude found a moon seed! Carrying {seeds.text}."),
    ])

for i, (cx, cy) in enumerate(BED_CELLS):
    garden.actor(f"Bed {i + 1}", *cell(cx, cy), bed_sprite, anim_speed=None, script=[
        if_(eq(grown[i], 1), [text("A moonflower glows softly.")], [
            if_(gt(seeds, 0), [
                dec(seeds),
                set_var(grown[i], 1),
                inc(planted),
                actor_set_frame(1),
                sfx("beep", pitch=5),
                if_(eq(planted, 3), [
                    text("All three moonflowers bloom at once!"),
                    camera_shake(0.5, 4),
                    sfx("crash", duration=0.4),
                    set_var(gate_open, 1),
                    actor_deactivate(p.actor_id("Garden", "Moon Gate")),
                    text("To the north, the moon gate swings open."),
                ], [
                    text(f"Planted! {planted.text} of 3 moonflowers are growing."),
                ]),
            ], [text("Soft soil, waiting for a moon seed.")]),
        ]),
    ])

garden.actor("Moon Gate", *cell(*GATE_CELL), gate_sprite, script=[
    text("The moon gate is sealed. Plant three moon seeds to open it."),
])
garden.actor("Sign", *cell(11, 5), sign_sprite, script=[
    text("MOON BEDS", "One seed for each bed."),
])
# Two cells north of the gate, inside the walled court.
garden.trigger("To Ending", 18, 2, 2, 2, script=[
    switch_scene(p.scene_id("Ending"), 9, 11, "down"),
])

p.scene("Ending", ending_bg, script=[
    wait(0.5),
    text("The moon garden is awake again.", "Thank you for helping Claude tend it.", "THE END"),
    ev("EVENT_RESET_VARIABLES"),
    switch_scene(p.scene_id("Title"), 0, 0),
])

title_scene = p.scene("Title", title_bg, type="LOGO", script=[
    await_input("start", "a"),
    switch_scene(garden.id, *START, "up"),
])

p.start(title_scene, 0, 0)
p.save()
