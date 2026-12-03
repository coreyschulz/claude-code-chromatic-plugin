#!/usr/bin/env python3
"""Claude Album - generator for the GB Studio project in this folder.

A short visual novel for the Game Boy Color. One winter, three people, a band
with one song. Three choices, four endings.

With S = the skill's scripts folder (../../scripts from here):

    $S/generate.sh .     # run this file: rewrite the GB Studio project files
    $S/build.sh .        # build build/rom/ClaudeAlbum.gbc

story.py holds the words, art.py the pictures, music.py the soundtrack.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gbs  # noqa: E402  the skill's authoring library; generate.sh puts it on the path
from gbs import ev, eq, if_, set_var, switch_scene, wait, await_input, uid  # noqa: E402

import art  # noqa: E402
import music  # noqa: E402

ROOT = Path(__file__).parent
p = gbs.Project(ROOT, name="Claude Album", author="Claude", color_mode="color")


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


# ------------------------------------------------------------------ fonts --
# One typeface in three inks: white for the text, and one colour for each
# heroine's name. The ink is a UI palette index, so the palette below decides
# what the colours are.
INKS = {"Album": (7, 24, 33), "Album Noelle": (134, 192, 108), "Album Iris": (48, 104, 80)}
FONT = {}
for font_name, ink in INKS.items():
    image = art.font_image()
    if ink != (7, 24, 33):
        image.putdata([ink if px == (7, 24, 33) else px for px in image.get_flattened_data()])
    filename = gbs.slug(font_name) + ".png"
    image.save(ROOT / "assets" / "fonts" / filename)
    write_json(ROOT / "assets" / "fonts" / filename.replace(".png", ".json"), {"name": font_name, "mapping": {}})
    FONT[font_name] = uid("font", font_name)
    write_json(ROOT / "assets" / "fonts" / f"{filename}.gbsres", {
        "_resourceType": "font", "id": FONT[font_name], "name": font_name, "symbol": f"font_{gbs.slug(font_name)}",
        "width": 128, "height": 112, "mapping": {}, "filename": filename,
    })
p.settings["defaultFontId"] = FONT["Album"]
art.frame_image().save(ROOT / "assets" / "ui" / "frame.png")
art.cursor_image().save(ROOT / "assets" / "ui" / "cursor.png")
# Dark box, white text; colours 1 and 2 are Noelle's red and Iris's blue.
UI_PALETTE = p.palette("Album UI", ["#101830", "#f08880", "#88a8f8", "#f8f8f8"])
p.ui_palette(UI_PALETTE)

# ------------------------------------------------------------------ music --
SONG = {}
for title, filename in music.write_all(ROOT / "assets" / "music").items():
    SONG[title] = uid("music", title)
    write_json(ROOT / "assets" / "music" / f"{filename}.gbsres", {
        "_resourceType": "music", "id": SONG[title], "name": title,
        "symbol": f"song_{gbs.slug(title)}", "settings": {}, "filename": filename, "type": "uge",
    })


def play(title: str) -> dict:
    return ev("EVENT_MUSIC_PLAY", musicId=SONG[title])


def hush() -> dict:
    return ev("EVENT_MUSIC_STOP")


# ---------------------------------------------------------------- sprites --
p.sprite_palettes(*[p.palette(name, [light, mid, mid, dark]) for name, (light, mid, dark) in art.SPRITE_PALETTES])


def portrait(name: str, frames: list, allowed: list[int]) -> str:
    """A 48x96 portrait whose 8x16 cells each carry their own palette."""
    sheet, slots = art.to_sprite(frames, allowed, name)
    width, height = frames[0].size
    sprite_id = p.sprite(name, sheet, gbs.frames_layout(len(frames)), frame_size=(width, height))
    data = p.sprites[name][0]
    for index, frame in enumerate(data["states"][0]["animations"][0]["frames"]):
        frame["tiles"] = [{
            "id": uid(sprite_id, "cell", str(index), str(cx), str(cy)),
            # x is measured from 8px left of the canvas centre, y up from the bottom row
            "x": cx * 8 - (width // 2 - 8), "y": (height // 16 - 1 - cy) * 16,
            "sliceX": index * width + cx * 8, "sliceY": cy * 16,
            "flipX": False, "flipY": False, "palette": 0, "paletteIndex": slot,
            "objPalette": "OBP0", "priority": False,
        } for (cx, cy), slot in slots[index].items() if slot is not None]
    return sprite_id


NOELLE = portrait("Noelle", art.noelle(), [0, 1, 2, 3])
IRIS = portrait("Iris", art.iris(), [4, 5, 6])
nobody = p.sprite("Nobody", gbs.sprite(["." * 16] * 16), "static")
p.player_sprite(nobody)

# Expression frames, in the order art.noelle() and art.iris() return them.
N = {"calm": 0, "smile": 1, "sad": 2, "bravesmile": 3, "cry": 4}
I = {"calm": 0, "smile": 1, "away": 2, "fury": 3, "tearsmile": 4}

# ------------------------------------------------------------ backgrounds --
BG, BG_PALETTES = {}, {}


def background(name: str, image) -> None:
    """Register a quantized picture with its own palettes and a palette per
    tile, rather than leaving GB Studio to guess them from the colours."""
    BG[name] = p.background(name, art.indexed(image))
    data = p.backgrounds[name][0]
    data["autoColor"] = False
    data["tileColors"] = gbs.encode_rle(image.info["tile_palette"])
    ids = []
    for k, colors in enumerate(image.info["palettes"]):
        colors = ["#%02x%02x%02x" % c for c in colors]
        ids.append(p.palette(f"{name} {k + 1}", (colors + [colors[-1]] * 4)[:4]))
    BG_PALETTES[name] = (ids + [""] * 7)[:7] + [UI_PALETTE]


for name, paint in art.BACKGROUNDS.items():
    background(name, paint())
ENDINGS = [["DEPARTURES"], ["LEFTOVER", "SNOW"], ["A GOOD", "HUSBAND"], ["THE RIGHT", "THING"]]
for number, ending_name in enumerate(ENDINGS, 1):
    top = 50 if len(ending_name) == 1 else 40
    background(f"Ending {number}", art.bg_card(
        [(f"ENDING {number} OF 4", top - 18, 1)]
        + [(part, top + 22 * row, 2) for row, part in enumerate(ending_name)]
        + [("CLAUDE ALBUM", 104, 1), ("PRESS START", 126, 1)], seed=40 + number))

# -------------------------------------------------------------- variables --
confession = p.var("Confession")     # 1 "I love you too", 2 "give me time"
platform = p.var("Platform")         # 1 held her, 2 got on the train
final = p.var("Final Choice")        # 1 first option, 2 second
ending = p.var("Ending")             # 1-4 once an ending is reached
menu = p.var("Menu")

# ------------------------------------------------------------- stagecraft --
BOX_WIDTH = 142          # pixels of text that fit on a line of the dialogue box
BOX = dict(avatarId="", minHeight=6, maxHeight=6, textX=1, textY=1, textHeight=4,
           position="bottom", clearPrevious=True, showFrame="true", speedIn=-3, speedOut=-3,
           closeWhen="key", closeButton="a")


def wrap(message: str, lines: int) -> list[str]:
    """Word-wrap by the real width of each glyph; returns pages of `lines` lines."""
    rows, row = [], ""
    for word in message.split(" "):
        trial = f"{row} {word}" if row else word
        if row and art.text_width(trial) > BOX_WIDTH:
            rows.append(row)
            row = word
        else:
            row = trial
    rows.append(row)
    if any(art.text_width(r) > BOX_WIDTH for r in rows):
        raise ValueError(f"a word is too long for the box: {message!r}")
    # Spread the lines evenly so a page never ends on one orphaned line.
    pages = -(-len(rows) // lines)
    per_page = -(-len(rows) // pages)
    return ["\n".join(rows[i:i + per_page]) for i in range(0, len(rows), per_page)]


class Script(list):
    """The events of one scene, written as stage directions."""

    def __init__(self, scene_name: str):
        super().__init__()
        self.scene_name = scene_name
        self.on_stage = None
        self.boxes = 0

    def actor(self, who: str) -> str:
        return p.actor_id(self.scene_name, who)

    def n(self, *paragraphs: str):
        """Narration: Claude, remembering."""
        for paragraph in paragraphs:
            pages = wrap(paragraph, 4)
            self.boxes += len(pages)
            self.append(ev("EVENT_TEXT", text=pages, **BOX))
        return self

    def _say(self, who: str, frames: dict, look: str, paragraphs):
        if self.on_stage != who:
            if self.on_stage:
                self.append(gbs.actor_hide(self.actor(self.on_stage)))
            self.on_stage = who
        self.append(gbs.actor_set_frame(frames[look], self.actor(who)))
        self.append(gbs.actor_show(self.actor(who)))
        tag = f"!F:{FONT['Album ' + who]}!{who}\n!F:{FONT['Album']}!"
        for paragraph in paragraphs:
            pages = [tag + page for page in wrap(paragraph, 3)]
            self.boxes += len(pages)
            self.append(ev("EVENT_TEXT", text=pages, **BOX))
        return self

    def noelle(self, look: str, *paragraphs: str):
        return self._say("Noelle", N, look, paragraphs)

    def iris(self, look: str, *paragraphs: str):
        return self._say("Iris", I, look, paragraphs)

    def face(self, who: str, look: str):
        """Change an expression without anyone speaking."""
        self.append(gbs.actor_set_frame((N if who == "Noelle" else I)[look], self.actor(who)))
        return self

    def clear(self):
        """Whoever is on stage leaves."""
        if self.on_stage:
            self.append(gbs.actor_hide(self.actor(self.on_stage)))
            self.on_stage = None
        return self

    def do(self, *events: dict):
        self.extend(events)
        return self

    def beat(self, seconds: float = 0.6):
        self.append(wait(seconds))
        return self

    def choose(self, var, first: str, second: str, then_first, then_second):
        self.append(ev("EVENT_MENU", variable=menu.id, items=2, option1=first, option2=second,
                       cancelOnLastOption=False, cancelOnB=False, layout="dialogue"))
        self.append(if_(eq(menu, 2), [set_var(var, 2), *then_second], [set_var(var, 1), *then_first]))
        return self

    def go(self, scene_name: str):
        self.append(switch_scene(p.scene_id(scene_name), 0, 0))
        return self


def branch(scene_name: str, on_stage=None) -> Script:
    """A sub-script for one arm of a choice, continuing with the same cast."""
    script = Script(scene_name)
    script.on_stage = on_stage
    return script


def door() -> dict:
    return gbs.sfx("tone", frequency=110, duration=0.12)


PORTRAIT_AT = (9, 11)
SCRIPTS: dict[str, tuple[str, Script, list[str]]] = {}


def scene(name: str, background: str, cast: tuple = ()) -> Script:
    """Declare a scene; fill in the Script it returns."""
    script = Script(name)
    script.append(gbs.actor_hide("player"))
    for who in cast:
        script.append(gbs.actor_hide(p.actor_id(name, who)))
    SCRIPTS[name] = (background, script, list(cast))
    return script


import story  # noqa: E402  (uses the names above)

story.write(sys.modules[__name__])

total = 0
order = list(SCRIPTS)
for name in order:
    background, script, cast = SCRIPTS[name]
    made = p.scene(name, BG[background], script=script)
    made.data["paletteIds"] = BG_PALETTES[background]
    for who in cast:
        made.actor(who, *PORTRAIT_AT, NOELLE if who == "Noelle" else IRIS, anim_speed=None)
    total += script.boxes
    if name == "Title":
        p.start(made, 0, 0)
print(f"{len(order)} scenes, about {total} text boxes at the top level of their scripts")
p.save()
