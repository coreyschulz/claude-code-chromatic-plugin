# Authoring a game with gbs.py

`scripts/gbs.py` writes a native GB Studio 4.3.2 project: `project.gbsproj`,
`project/**.gbsres` (settings, variables, palettes, scenes with their actors
and triggers) and `assets/**` (PNGs plus a `.gbsres` beside each). The game
lives in one generator script, conventionally `<project>/make_game.py`.
[`examples/MoonGarden/make_game.py`](../examples/MoonGarden/make_game.py) is a
complete worked game (title, play scene, ending, with its `playtest.steps`);
read it before writing a first generator.
[`examples/ClaudeAlbum`](../examples/ClaudeAlbum) is a larger one, a visual
novel, and shows what this page does not cover: 48x96 portraits with a palette
per 8x16 cell, painted backgrounds with hand-assigned palettes, a custom
variable-width font, music written from Python, and a playtest that walks
every branch. Its README says where each of those lives. This page is the API
and the rules the hardware and engine impose.

## Skeleton

```python
from pathlib import Path
import gbs
from gbs import text, if_, eq, set_var, switch_scene

p = gbs.Project(Path(__file__).parent, name="My Game", author="Me")   # creates the project on first run

hero = p.sprite("Hero", gbs.sheet(down, up, right), "actor")
p.player_sprite(hero)
room_bg = p.background("Room", gbs.tilemap(ROOM, TILES))
done = p.var("Quest Done")

room = p.scene("Room", room_bg, collisions=gbs.collisions_from(ROOM, "#", cell=2))
room.actor("Chest", 10, 9, chest_sprite, script=[set_var(done, 1), text("Got it!")])
room.trigger("Exit", 18, 16, 2, 2, script=[switch_scene(p.scene_id("Outside"), 4, 9, "down")])

p.start(room, 9, 9)
p.save()
```

Run it with `scripts/generate.sh <project folder>`, which runs `make_game.py`
with `gbs.py` importable and the right Python (PyBoy's venv, which has
Pillow). Re-running is
safe: ids come from names, so references stay stable, and scenes the generator
wrote earlier are replaced. Scenes made by hand in the GB Studio editor are
left alone; hand edits to generated scenes are overwritten.

## Coordinates and sizes

- The screen is 20x18 tiles of 8x8 pixels (160x144). Scenes can be larger and
  scroll; backgrounds must be multiples of 8 and at least 160x144.
- Positions are in tiles. A 16x16 actor at `(x, y)` covers columns `x..x+1`
  and rows `y-1..y`: its position is its bottom-left tile.
- Drawing maps in 16x16 cells (one character = one cell) keeps art and
  collisions aligned with 16x16 characters. Then a cell `(cx, cy)` is tile
  `(cx*2, cy*2+1)` for actors and the player, and `collisions_from(rows,
  solid_chars, cell=2)` produces the collision list.
- The player's collision box is its full 16x16, so corridors must be at least
  2 tiles (one cell) wide.
- A dialogue box covers the bottom 5 tile rows. Keep whatever the player
  should see during dialogue above row 13.

## Pixel art

Backgrounds are full-colour PNGs; GB Studio extracts palettes at build time.
`p.background()` refuses images that break the hardware limits:

- at most 4 colours in any 8x8 tile;
- at most 7 four-colour palettes across the whole image (the 8th is the
  dialogue UI). Tiles that share colours share palettes, so design a few
  material palettes (grass, stone, water...) and keep each tile inside one;
- at most 384 distinct 8x8 tiles in colour mode (192 in mono or mixed).

Helpers: `grid(rows, legend)` (ASCII to image, one character per pixel),
`tilemap(rows, tiles)` (compose a map from equally sized tile images),
`draw_text(image, "TITLE", x, y, fg, scale=2)` for fixed text in a picture.
Tiles can also be drawn with Pillow's `ImageDraw` directly.

Sprites use exactly four pixel values. With `gbs.sprite(rows)`: `.`
transparent, `1` light, `2` mid, `3` dark. The real colours come from a
sprite palette slot: `p.sprite_palettes(pal0, pal1, ...)` fills slots 0-7 and
each sprite picks one with `palette_slot=`. A palette is four colours,
lightest first; the third is never shown on sprites, so repeat the second.

Colours everywhere (background PNGs and `p.palette`) are given as they should
look on the handheld's screen. The library converts palettes to the raw
values the hardware needs; the emulator screenshots from `playtest.py` are
converted the other way, so they also show the handheld's look.

## Sprite layouts

Frames are 16x16, left to right in the sheet (`gbs.sheet(a, b, c)`).

| layout | frames | use |
| --- | --- | --- |
| `"static"` | 1 | objects that never turn |
| `"actor"` | down, up, right | characters that turn (left is mirrored) |
| `"actor_animated"` | down, down-step, up, up-step, right, right-step | the player and walking characters |
| `gbs.frames_layout(n)` | n looks | an object that changes look: closed/open, empty/full |

For a multi-look object, place the actor with `anim_speed=None` and switch
with `actor_set_frame(n)`. Give each frame its own palette slot with
`palette_slot=[a, b]`.

## Engine rules that bite

- **Actors that share a sprite share its tiles.** `actor_set_sprite` on one of
  them changes how all of them look. Use `frames_layout` and
  `actor_set_frame` to change a single actor.
- **A sprite with several frames cycles through them** unless the actor has
  `anim_speed=None`.
- **Scene state is rebuilt on every load.** Deactivated actors, changed
  frames and moved actors reset when the scene reloads. Keep the truth in
  variables and start the scene's `script` with `if_(eq(var, 1), [...])`
  lines that reapply it.
- `actor_deactivate()` hides an actor and removes its collision;
  `actor_hide()` only hides it.
- Actors block the player. An actor's `script` runs when the player presses A
  while facing it; a trigger's script runs when the player walks into it.
- Limits per scene: 20 actors, 30 triggers.
- `type="LOGO"` scenes show a full 160x144 picture with no player; use them
  for title cards and wait with `await_input("start", "a")`. Put any words in
  the picture with `draw_text` rather than a dialogue box.
- A scene's script runs to the end before the player gets control, so an
  ending scene can show text and then `switch_scene` without the player
  wandering.
- `text()` wraps to 18 columns and 3 lines per box. Print a variable with
  `f"Carrying {var.text}."`.
- `ev("EVENT_RESET_VARIABLES")` zeroes every variable, for "play again".

## Sound

`sfx("beep", pitch=1..8)`, `sfx("tone", frequency=Hz, duration=s)` and
`sfx("crash")` need no assets. Music needs a `.uge` file in `assets/music`
with a `.gbsres` beside it, then `ev("EVENT_MUSIC_PLAY", musicId=<its id>)`.
`examples/ClaudeAlbum/music.py` writes `.uge` files from note data, and its
`make_game.py` registers them.

## Everything else

`references/events.md` lists every event with its arguments. For a field this
page does not cover, GB Studio's sample project is the reference for the file
format: `~/.chromatic-dev/gb-studio/appData/templates/gbs2/`.

The project opens in the GB Studio 4.3.2 desktop editor unchanged, if the user
wants to edit by hand:
https://github.com/chrismaltby/gb-studio/releases/tag/v4.3.2
