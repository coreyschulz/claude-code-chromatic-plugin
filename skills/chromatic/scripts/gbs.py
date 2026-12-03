"""gbs.py - author GB Studio 4.x projects as native resource files.

A game is described by a small Python generator script that imports this module
and calls Project.save(). The result is an ordinary GB Studio project (it opens
in the GB Studio editor and builds with gb-studio-cli). IDs are derived from
names, so re-running the generator keeps every reference stable.

Run generators with the toolchain's Python (it has Pillow):
    ~/.chromatic-dev/venv/bin/python make_game.py

Coordinates are in 8x8 tiles. A 16x16 actor placed at (x, y) covers columns
x..x+1 and rows y-1..y (its position is its bottom-left tile).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import uuid
from pathlib import Path

from PIL import Image

HOME = Path(os.environ.get("CHROMATIC_HOME", Path.home() / ".chromatic-dev"))
TEMPLATE = HOME / "gb-studio" / "appData" / "templates" / "blank"
_NS = uuid.UUID("6f0a1c1e-8d0b-4c41-9a56-63a1c0de7a11")

SCREEN_W, SCREEN_H = 20, 18          # tiles
DIALOGUE_COLS, DIALOGUE_LINES = 18, 3
MAX_ACTORS, MAX_TRIGGERS = 20, 30
MAX_TILES = {"mono": 192, "mixed": 192, "color": 384}


def uid(*parts: str) -> str:
    """Deterministic UUID for a named thing."""
    return str(uuid.uuid5(_NS, "/".join(parts)))


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "x"


# --------------------------------------------------------------------------
# Script values and events
# --------------------------------------------------------------------------
class Var:
    """A global variable. Use `.text` to print its value inside dialogue."""

    def __init__(self, id: str, name: str):
        self.id, self.name = id, name

    @property
    def text(self) -> str:
        return f"${self.id.zfill(2)}$"


def val(x):
    """Coerce an int / bool / Var / value-dict into a GB Studio script value."""
    if isinstance(x, dict):
        return x
    if isinstance(x, bool):
        return {"type": "true" if x else "false"}
    if isinstance(x, Var):
        return {"type": "variable", "value": x.id}
    if isinstance(x, (int, float)):
        return {"type": "number", "value": x}
    raise TypeError(f"not a script value: {x!r}")


def _binary(op):
    return lambda a, b: {"type": op, "valueA": val(a), "valueB": val(b)}


eq, ne, gt, gte, lt, lte = (_binary(o) for o in ("eq", "ne", "gt", "gte", "lt", "lte"))
add, sub, mul, and_, or_ = (_binary(o) for o in ("add", "sub", "mul", "and", "or"))


def ev(command: str, _children: dict | None = None, **args) -> dict:
    """Any GB Studio event. See references/events.md for commands and args."""
    event = {"command": command, "args": args}
    if _children:
        event["children"] = {k: list(v) for k, v in _children.items()}
    return event


def wrap(message: str, cols: int = DIALOGUE_COLS, lines: int = DIALOGUE_LINES) -> list[str]:
    """Word-wrap dialogue into pages that fit the default text box."""
    rows: list[str] = []
    for paragraph in message.split("\n"):
        row = ""
        for word in paragraph.split(" "):
            # A variable token such as $03$ prints as a short number.
            width = lambda s: len(re.sub(r"\$\d+\$", "00", s))
            if row and width(row + " " + word) > cols:
                rows.append(row)
                row = word
            else:
                row = f"{row} {word}" if row else word
        rows.append(row)
    return ["\n".join(rows[i:i + lines]) for i in range(0, len(rows), lines)]


def text(*messages: str, avatar: str = "") -> dict:
    """Dialogue. Each message is wrapped and split into as many boxes as needed."""
    pages = [page for message in messages for page in wrap(message)]
    return ev("EVENT_TEXT", text=pages, avatarId=avatar)


def set_var(var: Var, value) -> dict:
    return ev("EVENT_SET_VALUE", variable=var.id, value=val(value))


def inc(var: Var) -> dict:
    return ev("EVENT_INC_VALUE", variable=var.id)


def dec(var: Var) -> dict:
    return ev("EVENT_DEC_VALUE", variable=var.id)


def if_(condition, then=(), else_=()) -> dict:
    """Branch on a condition built with eq/ne/gt/gte/lt/lte/and_/or_."""
    return ev("EVENT_IF", {"true": then, "false": else_}, condition=condition)


def switch_scene(scene_id: str, x: int, y: int, direction: str = "", fade: int = 2) -> dict:
    return ev("EVENT_SWITCH_SCENE", sceneId=scene_id, x=val(x), y=val(y),
              direction=direction, fadeSpeed=str(fade))


def actor_deactivate(actor_id: str = "$self$") -> dict:
    """Hide an actor and remove its collision until the scene reloads."""
    return ev("EVENT_ACTOR_DEACTIVATE", actorId=actor_id)


def actor_activate(actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_ACTIVATE", actorId=actor_id)


def actor_hide(actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_HIDE", actorId=actor_id)


def actor_show(actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_SHOW", actorId=actor_id)


def actor_set_sprite(sprite_id: str, actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_SET_SPRITE", actorId=actor_id, spriteSheetId=sprite_id)


def actor_set_frame(frame: int, actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_SET_FRAME", actorId=actor_id, frame=val(frame))


def actor_set_position(x: int, y: int, actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_SET_POSITION", actorId=actor_id, x=val(x), y=val(y))


def actor_set_direction(direction: str, actor_id: str = "$self$") -> dict:
    return ev("EVENT_ACTOR_SET_DIRECTION", actorId=actor_id,
              direction={"type": "direction", "value": direction})


def wait(seconds: float) -> dict:
    return ev("EVENT_WAIT", time=val(seconds), frames=val(30), units="time")


def sfx(kind: str = "beep", pitch: int = 4, frequency: int = 200, duration: float = 0.2,
        effect: int = 0, wait_for: bool = False) -> dict:
    """Built-in sound: kind is 'beep' (pitch 1-8), 'tone' (frequency Hz) or 'crash'."""
    return ev("EVENT_SOUND_PLAY_EFFECT", type=kind, priority="medium", pitch=pitch,
              frequency=frequency, duration=duration, wait=wait_for, effect=effect)


def camera_shake(seconds: float = 0.5, magnitude: int = 5) -> dict:
    return ev("EVENT_CAMERA_SHAKE", time=seconds, frames=30, units="time",
              shakeDirection="horizontal", magnitude=val(magnitude))


def await_input(*buttons: str) -> dict:
    """Pause the script until one of the buttons is pressed (a, b, start, select, up...)."""
    return ev("EVENT_AWAIT_INPUT", input=list(buttons or ("a", "b")))


def hide_sprites() -> dict:
    return ev("EVENT_HIDE_SPRITES")


def show_sprites() -> dict:
    return ev("EVENT_SHOW_SPRITES")


def fade_in(speed: int = 2) -> dict:
    return ev("EVENT_FADE_IN", speed=str(speed))


def fade_out(speed: int = 2) -> dict:
    return ev("EVENT_FADE_OUT", speed=str(speed))


# --------------------------------------------------------------------------
# Pixel art
# --------------------------------------------------------------------------
# Sprite PNGs may only use these four colours. In colour mode the sprite's
# palette supplies the real colours: light -> colour 1, mid -> colour 2,
# dark -> colour 4 (colour 3 of a sprite palette is never shown).
SPRITE_COLORS = {".": "#65ff00", "1": "#e0f8cf", "2": "#86c06c", "3": "#071821"}


def _rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


_RAW_FOR_SEEN: dict[tuple[int, int, int], tuple[int, int, int]] = {}


def raw_color(color: str) -> str:
    """The value to store so the Game Boy Color screen shows `color`.

    The console's LCD mutes and shifts colours. GB Studio compensates for
    background PNGs at build time but stores palette colours as given, so
    palettes are compensated here with the same colour model.
    """
    seen = _rgb(color)
    if not _RAW_FOR_SEEN:
        for r in range(32):
            for g in range(32):
                for b in range(32):
                    shown = ((r * 13 + g * 2 + b) >> 1, (g * 3 + b) << 1, (r * 3 + g * 2 + b * 11) >> 1)
                    _RAW_FOR_SEEN[shown] = (round(r / 31 * 255), round(g / 31 * 255), round(b / 31 * 255))
    best = _RAW_FOR_SEEN.get(seen) or _RAW_FOR_SEEN[min(
        _RAW_FOR_SEEN, key=lambda s: (s[0] - seen[0]) ** 2 + (s[1] - seen[1]) ** 2 + (s[2] - seen[2]) ** 2)]
    return "%02X%02X%02X" % best


def grid(rows: list[str], legend: dict[str, str]) -> Image.Image:
    """Turn ASCII rows into an image, one character per pixel."""
    height, width = len(rows), len(rows[0])
    image = Image.new("RGB", (width, height))
    for y, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"row {y} is {len(row)} wide, expected {width}: {row!r}")
        for x, char in enumerate(row):
            if char not in legend:
                raise ValueError(f"character {char!r} at ({x},{y}) is not in the legend")
            image.putpixel((x, y), _rgb(legend[char]))
    return image


def sprite(rows: list[str]) -> Image.Image:
    """A sprite frame from ASCII rows using '.', '1', '2', '3' (see SPRITE_COLORS)."""
    return grid(rows, SPRITE_COLORS)


def sheet(*frames: Image.Image) -> Image.Image:
    """Join equally sized frames left to right into one sprite sheet."""
    width, height = frames[0].size
    image = Image.new("RGB", (width * len(frames), height))
    for index, frame in enumerate(frames):
        image.paste(frame, (index * width, 0))
    return image


def flip(image: Image.Image) -> Image.Image:
    return image.transpose(Image.FLIP_LEFT_RIGHT)


def tilemap(rows: list[str], tiles: dict[str, Image.Image]) -> Image.Image:
    """Compose a background from equally sized tiles, one character per tile."""
    cell_w, cell_h = next(iter(tiles.values())).size
    image = Image.new("RGB", (len(rows[0]) * cell_w, len(rows) * cell_h))
    for y, row in enumerate(rows):
        if len(row) != len(rows[0]):
            raise ValueError(f"map row {y} is {len(row)} wide, expected {len(rows[0])}")
        for x, char in enumerate(row):
            if char not in tiles:
                raise ValueError(f"map character {char!r} at ({x},{y}) has no tile")
            image.paste(tiles[char], (x * cell_w, y * cell_h))
    return image


def draw_text(image: Image.Image, message: str, x: int, y: int, fg: str, bg: str | None = None,
              scale: int = 1, font: Path | None = None) -> None:
    """Stamp font glyphs onto a background. x and y are in 8px tiles; each
    glyph is 8*scale pixels square. Use it for titles and other fixed text."""
    font_image = Image.open(font or TEMPLATE / "assets" / "fonts" / "gbs-mono.png").convert("L")
    size = 8 * scale
    for index, char in enumerate(message):
        code = ord(char) - 32
        if not 0 <= code < 16 * (font_image.height // 8):
            code = ord("?") - 32
        glyph = font_image.crop(((code % 16) * 8, (code // 16) * 8, (code % 16) * 8 + 8, (code // 16) * 8 + 8))
        for gy in range(size):
            for gx in range(size):
                ink = glyph.getpixel((gx // scale, gy // scale)) < 128
                if ink:
                    image.putpixel((x * 8 + index * size + gx, y * 8 + gy), _rgb(fg))
                elif bg:
                    image.putpixel((x * 8 + index * size + gx, y * 8 + gy), _rgb(bg))


def collisions_from(rows: list[str], solid: str, cell: int = 1) -> list[int]:
    """Collision list from an ASCII map. `solid` lists the blocking characters;
    `cell` is how many 8px tiles each character spans (2 for 16x16 map cells)."""
    out: list[int] = []
    for row in rows:
        line = [0xF if char in solid else 0 for char in row for _ in range(cell)]
        out.extend(line * cell)
    return out


def check_background(image: Image.Image, color_mode: str = "color") -> dict:
    """Validate a full-colour background against Game Boy Color limits."""
    problems = []
    width, height = image.size
    if width % 8 or height % 8:
        problems.append(f"size {width}x{height} is not a multiple of 8")
    if width < 160 or height < 144:
        problems.append(f"size {width}x{height} is smaller than one 160x144 screen")
    if width > 2040 or height > 2040 or (width // 8) * (height // 8) > 16380:
        problems.append("background is too large")
    rgb = image.convert("RGB")
    unique, tile_colors = set(), []
    for ty in range(height // 8):
        for tx in range(width // 8):
            tile = rgb.crop((tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8))
            unique.add(tile.tobytes())
            # The console stores 5 bits per channel.
            colors = frozenset((r >> 3, g >> 3, b >> 3) for r, g, b in tile.get_flattened_data())
            if len(colors) > 4:
                problems.append(f"tile ({tx},{ty}) uses {len(colors)} colours (max 4)")
            tile_colors.append(colors)
    # Greedy estimate of how many 4-colour palettes the tiles need.
    palettes: list[set] = []
    for colors in sorted(set(tile_colors), key=len, reverse=True):
        if len(colors) > 4 or any(colors <= p for p in palettes):
            continue
        fit = min((p for p in palettes if len(p | colors) <= 4), key=lambda p: len(p | colors), default=None)
        if fit is None:
            palettes.append(set(colors))
        else:
            fit |= colors
    if len(palettes) > 7:
        problems.append(f"needs about {len(palettes)} palettes (max 7; the 8th is the dialogue UI)")
    limit = MAX_TILES[color_mode]
    if len(unique) > limit:
        problems.append(f"{len(unique)} unique tiles (max {limit} in {color_mode} mode)")
    return {"unique_tiles": len(unique), "palettes": len(palettes), "problems": problems}


def check_sprite(image: Image.Image) -> list[str]:
    allowed = {_rgb(c) for c in SPRITE_COLORS.values()}
    used = set(image.convert("RGB").get_flattened_data())
    problems = [f"colour #{r:02x}{g:02x}{b:02x} is not a sprite colour" for r, g, b in used - allowed]
    if image.width % 8 or image.height % 8:
        problems.append(f"size {image.size} is not a multiple of 8")
    return problems


# --------------------------------------------------------------------------
# Sprite animation layouts (frames are 16x16, left to right in the sheet)
# --------------------------------------------------------------------------
# GB Studio animation slots: 0 right, 1 left, 2 up, 3 down (idle), then the
# same four while moving (4-7). Left is the right frames mirrored.
LAYOUTS = {
    # one frame, never turns
    "static": ("fixed", {0: [0]}),
    # 3 frames: down, up, right
    "actor": ("multi", {0: [2], 2: [1], 3: [0]}),
    # 6 frames: down, down-step, up, up-step, right, right-step
    "actor_animated": ("multi_movement", {0: [4], 2: [2], 3: [0], 4: [5, 4], 6: [3, 2], 7: [1, 0]}),
}


def frames_layout(count: int):
    """Layout for an object with `count` looks (closed/open, empty/full...).
    Place the actor with anim_speed=None and switch looks with actor_set_frame(n)."""
    return ("fixed", {0: list(range(count))})


def _sprite_states(key: str, layout, palette_slot, frame_w: int, frame_h: int):
    kind, slots = LAYOUTS[layout] if isinstance(layout, str) else layout
    # One palette slot for the whole sheet, or one per frame of the sheet.
    slot_for = (lambda frame: palette_slot[frame]) if isinstance(palette_slot, (list, tuple)) else (lambda frame: palette_slot)
    animations = []
    for slot in range(8):
        frames = []
        for f_index, frame in enumerate(slots.get(slot, [None])):
            tiles = []
            if frame is not None:
                for column in range(frame_w // 8):
                    for row in range(frame_h // 16):
                        tiles.append({
                            "id": uid(key, "tile", str(slot), str(f_index), str(column), str(row)),
                            "x": column * 8, "y": (frame_h // 16 - 1 - row) * 16,
                            "sliceX": frame * frame_w + column * 8, "sliceY": row * 16,
                            "flipX": False, "flipY": False,
                            "palette": 0, "paletteIndex": slot_for(frame),
                            "objPalette": "OBP0", "priority": False,
                        })
            frames.append({"id": uid(key, "frame", str(slot), str(f_index)), "tiles": tiles})
        animations.append({"id": uid(key, "anim", str(slot)), "frames": frames})
    return [{"id": uid(key, "state"), "name": "", "animationType": kind,
             "flipLeft": kind != "fixed", "animations": animations}]


# --------------------------------------------------------------------------
# Project
# --------------------------------------------------------------------------
def encode_rle(values: list[int]) -> str:
    """GB Studio's run-length encoding for collisions and tile colours."""
    out, last, count = "", None, 0
    for value in values:
        if value != last:
            if count == 1:
                out += "!"
            elif count > 1:
                out += f"{count:x}+"
            last, count = value, 0
            out += f"{value % 256:02x}"
        count += 1
    if count == 1:
        out += "!"
    elif count > 1:
        out += f"{count:x}+"
    return out


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


class Scene:
    def __init__(self, project: "Project", name: str, data: dict):
        self.project, self.name, self.data = project, name, data
        self.id = data["id"]
        self.actors: list[dict] = []
        self.triggers: list[dict] = []

    def actor_id(self, name: str) -> str:
        return uid("actor", self.name, name)

    def actor(self, name: str, x: int, y: int, sprite: str, script=(), *, direction: str = "down",
              frame: int = 0, animate: bool = False, start_script=(), update_script=(),
              collision_group: str = "", persistent: bool = False, move_speed: int = 1,
              anim_speed: int | None = 15) -> str:
        """Add an actor. `script` runs when the player presses A facing it.
        anim_speed=None stops the sprite cycling through its frames, which a
        multi-look object (frames_layout) needs so actor_set_frame sticks."""
        if len(self.actors) >= MAX_ACTORS:
            raise ValueError(f"scene {self.name!r} already has {MAX_ACTORS} actors")
        actor = {
            "_resourceType": "actor", "id": self.actor_id(name), "_index": len(self.actors),
            "symbol": f"actor_{slug(self.name)}_{slug(name)}", "prefabId": "", "name": name,
            "coordinateType": "tiles", "x": x, "y": y, "frame": frame, "animate": animate,
            "spriteSheetId": sprite, "paletteId": "", "direction": direction,
            "moveSpeed": move_speed, "animSpeed": 255 if anim_speed is None else anim_speed, "isPinned": False, "persistent": persistent,
            "collisionGroup": collision_group, "collisionExtraFlags": [],
            "prefabScriptOverrides": {}, "script": list(script), "startScript": list(start_script),
            "updateScript": list(update_script), "hit1Script": [], "hit2Script": [], "hit3Script": [],
        }
        self.actors.append(actor)
        return actor["id"]

    def trigger(self, name: str, x: int, y: int, width: int, height: int, script=(), leave_script=()) -> str:
        """Add a zone whose `script` runs when the player walks into it."""
        if len(self.triggers) >= MAX_TRIGGERS:
            raise ValueError(f"scene {self.name!r} already has {MAX_TRIGGERS} triggers")
        trigger = {
            "_resourceType": "trigger", "id": uid("trigger", self.name, name), "_index": len(self.triggers),
            "symbol": f"trigger_{slug(self.name)}_{slug(name)}", "prefabId": "", "name": name,
            "x": x, "y": y, "width": width, "height": height, "prefabScriptOverrides": {},
            "script": list(script), "leaveScript": list(leave_script),
        }
        self.triggers.append(trigger)
        return trigger["id"]


class Project:
    """Create (or reopen) a GB Studio project folder and fill it with resources."""

    def __init__(self, path: str | Path, name: str | None = None, author: str = "",
                 color_mode: str = "color"):
        self.root = Path(path).expanduser().resolve()
        self.file = self.root / "project.gbsproj"
        self.color_mode = color_mode
        if not self.file.exists():
            if not TEMPLATE.is_dir():
                raise SystemExit(f"GB Studio template not found at {TEMPLATE}; run setup.sh apply")
            if not self.root.parent.is_dir():
                raise SystemExit(f"parent folder does not exist: {self.root.parent}")
            # The folder may already hold the generator script, but never a
            # half-made project that copying the template would overwrite.
            if any((self.root / part).exists() for part in ("project", "assets", "plugins")):
                raise SystemExit(f"{self.root} has project files but no project.gbsproj; not overwriting")
            # The template brings its own .gitignore; a project that already has one keeps it.
            ignore = self.root / ".gitignore"
            kept = ignore.read_text() if ignore.exists() else None
            shutil.copytree(TEMPLATE, self.root, dirs_exist_ok=True)
            if kept is not None:
                ignore.write_text(kept)
            # Drop the template's sample art; the game supplies its own.
            for stale in ("assets/backgrounds/placeholder.png", "assets/sprites/actor.png",
                          "assets/sprites/actor_animated.png", "assets/sprites/static.png"):
                (self.root / stale).unlink(missing_ok=True)
                (self.root / f"{stale}.gbsres").unlink(missing_ok=True)
            header = json.loads(self.file.read_text())
            header["name"] = name or self.root.name
            header["author"] = author
            _write_json(self.file, header)
        self.settings_path = self.root / "project" / "settings.gbsres"
        self.settings = json.loads(self.settings_path.read_text())
        self.settings["colorMode"] = color_mode
        self.vars: list[Var] = []
        self.palettes: dict[str, dict] = {}
        self.backgrounds: dict[str, tuple[dict, Image.Image]] = {}
        self.sprites: dict[str, tuple[dict, Image.Image]] = {}
        self.scenes: list[Scene] = []

    # -- ids usable before the thing is defined ---------------------------
    def scene_id(self, name: str) -> str:
        return uid("scene", name)

    def actor_id(self, scene_name: str, actor_name: str) -> str:
        return uid("actor", scene_name, actor_name)

    # -- resources --------------------------------------------------------
    def var(self, name: str) -> Var:
        variable = Var(str(len(self.vars)), name)
        self.vars.append(variable)
        return variable

    def palette(self, name: str, colors: list[str]) -> str:
        """A 4-colour palette, lightest first, given as the colours should look
        on the handheld's screen (the same convention as background PNGs)."""
        if len(colors) != 4:
            raise ValueError("a palette has exactly 4 colours")
        if self.settings.get("colorCorrection", "default") == "default":
            colors = [raw_color(c) for c in colors]
        else:
            colors = [c.lstrip("#").upper() for c in colors]
        pid = uid("palette", name)
        self.palettes[name] = {"_resourceType": "palette", "id": pid, "name": name, "colors": colors}
        return pid

    def sprite_palettes(self, *palette_ids: str) -> None:
        """Fill sprite palette slots 0-7; a sprite picks one with palette_slot."""
        slots = list(palette_ids)[:8]
        slots += ["default-sprite"] * (8 - len(slots))
        self.settings["defaultSpritePaletteIds"] = slots

    def ui_palette(self, palette_id: str) -> None:
        """Palette for dialogue boxes and menus."""
        self.settings["defaultUIPaletteId"] = palette_id
        self.settings["defaultBackgroundPaletteIds"][7] = palette_id

    def background(self, name: str, image: Image.Image) -> str:
        """A full-colour background. Palettes are extracted automatically at build."""
        report = check_background(image, self.color_mode)
        if report["problems"]:
            raise ValueError(f"background {name!r}: " + "; ".join(report["problems"][:6]))
        bid = uid("background", name)
        self.backgrounds[name] = ({
            "_resourceType": "background", "id": bid, "name": name, "symbol": f"bg_{slug(name)}",
            "tileColors": "", "filename": f"{slug(name)}.png",
            "width": image.width // 8, "height": image.height // 8,
            "imageWidth": image.width, "imageHeight": image.height, "autoColor": True,
        }, image)
        return bid

    def sprite(self, name: str, image: Image.Image, layout="static", palette_slot: int | list[int] = 0,
               frame_size: tuple[int, int] = (16, 16), bounds: tuple[int, int, int, int] = (0, -8, 16, 16)) -> str:
        """A sprite sheet. `layout` is a LAYOUTS key or (animationType, {slot: [frames]}).
        `palette_slot` is one sprite palette slot, or a list with one per frame."""
        problems = check_sprite(image)
        if problems:
            raise ValueError(f"sprite {name!r}: " + "; ".join(problems[:6]))
        sid = uid("sprite", name)
        frame_w, frame_h = frame_size
        self.sprites[name] = ({
            "_resourceType": "sprite", "id": sid, "name": name, "symbol": f"sprite_{slug(name)}",
            "numTiles": 0, "canvasOriginX": 0, "canvasOriginY": 0,
            "canvasWidth": frame_w, "canvasHeight": frame_h,
            "boundsX": bounds[0], "boundsY": bounds[1], "boundsWidth": bounds[2], "boundsHeight": bounds[3],
            "animSpeed": 15, "filename": f"{slug(name)}.png", "width": image.width, "height": image.height,
            "states": _sprite_states(sid, layout, palette_slot, frame_w, frame_h),
        }, image)
        return sid

    def player_sprite(self, sprite_id: str) -> None:
        self.settings["defaultPlayerSprites"] = {k: sprite_id for k in self.settings["defaultPlayerSprites"]}

    def scene(self, name: str, background: str, *, type: str = "TOPDOWN", collisions: list[int] | None = None,
              script=(), player_sprite: str | None = None) -> Scene:
        """Add a scene. `script` runs every time the scene loads."""
        info = next(data for data, _ in self.backgrounds.values() if data["id"] == background)
        width, height = info["width"], info["height"]
        collisions = collisions if collisions is not None else [0] * (width * height)
        if len(collisions) != width * height:
            raise ValueError(f"scene {name!r}: {len(collisions)} collision cells for {width}x{height} tiles")
        index = len(self.scenes)
        data = {
            "_resourceType": "scene", "id": self.scene_id(name), "_index": index, "type": type,
            "name": name, "symbol": f"scene_{slug(name)}",
            "x": 40 + (index % 4) * 360, "y": 40 + (index // 4) * 360,
            "width": width, "height": height, "backgroundId": background, "tilesetId": "",
            "colorModeOverride": "none", "paletteIds": [], "spritePaletteIds": [], "autoFadeSpeed": 1,
            "script": list(script), "playerHit1Script": [], "playerHit2Script": [], "playerHit3Script": [],
            "collisions": encode_rle(collisions),
        }
        if player_sprite:
            data["playerSpriteSheetId"] = player_sprite
        scene = Scene(self, name, data)
        self.scenes.append(scene)
        return scene

    def start(self, scene: Scene, x: int, y: int, direction: str = "down") -> None:
        self.settings.update(startSceneId=scene.id, startX=x, startY=y, startDirection=direction)

    # -- output -----------------------------------------------------------
    def _stamp(self, events: list, key: str) -> None:
        """Give every event a stable id derived from where it sits."""
        for index, event in enumerate(events):
            event["id"] = uid(key, str(index), event["command"])
            for branch, children in event.get("children", {}).items():
                self._stamp(children, f"{key}/{index}/{branch}")

    def save(self) -> None:
        if not self.settings.get("startSceneId"):
            raise ValueError("call project.start(scene, x, y) before save()")
        _write_json(self.settings_path, self.settings)
        _write_json(self.root / "project" / "variables.gbsres", {
            "_resourceType": "variables",
            "variables": [{"id": v.id, "name": v.name, "symbol": f"var_{slug(v.name)}"} for v in self.vars],
            "constants": [],
        })
        for name, palette in self.palettes.items():
            _write_json(self.root / "project" / "palettes" / f"{slug(name)}.gbsres", palette)
        for folder, items in (("backgrounds", self.backgrounds), ("sprites", self.sprites)):
            for data, image in items.values():
                target = self.root / "assets" / folder / data["filename"]
                target.parent.mkdir(parents=True, exist_ok=True)
                image.save(target)
                _write_json(Path(f"{target}.gbsres"), data)

        scenes_dir = self.root / "project" / "scenes"
        # Remove scenes an earlier run of a generator wrote; hand-made ones stay.
        for existing in scenes_dir.glob("*/scene.gbsres"):
            data = json.loads(existing.read_text())
            if data.get("id") == self.scene_id(data.get("name", "")):
                shutil.rmtree(existing.parent)
        for scene in self.scenes:
            folder = scenes_dir / slug(scene.name)
            self._stamp(scene.data["script"], f"scene/{scene.name}")
            _write_json(folder / "scene.gbsres", scene.data)
            for kind, entities, scripts in (
                ("actors", scene.actors, ("script", "startScript", "updateScript")),
                ("triggers", scene.triggers, ("script", "leaveScript")),
            ):
                for entity in entities:
                    for key in scripts:
                        self._stamp(entity[key], f"{kind}/{scene.name}/{entity['name']}/{key}")
                    _write_json(folder / kind / f"{slug(entity['name'])}.gbsres", entity)
        print(f"saved {self.file}: {len(self.scenes)} scenes, {len(self.backgrounds)} backgrounds, "
              f"{len(self.sprites)} sprites, {len(self.vars)} variables")
