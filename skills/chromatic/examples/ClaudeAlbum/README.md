# Claude Album

A short visual novel for the Game Boy Color, made for the ModRetro Chromatic.
One winter, three people, a band with one song. Claude never tells a lie, and
that turns out not to be the same thing as being honest.

- **Play time:** 10-15 minutes a route. Three choices, four endings.
- **Controls:** A advances the text. Up/Down and A at a choice. Start on the
  title and ending cards.

## Layout

| File | What it holds |
| --- | --- |
| `make_game.py` | The generator: fonts, palettes, sprites, scenes, the stage directions |
| `story.py` | Every word of the script, and the route map (read its docstring) |
| `art.py` | All pictures, drawn in code: backgrounds, the two portraits, the font |
| `music.py` | The soundtrack as note data, written out as hUGETracker `.uge` files |
| `playthrough.py` | Plays all four routes in the emulator and checks them |
| `playtest.steps` | A quick smoke test of the opening |

Only these files are kept in git. `assets/`, `project/` and `project.gbsproj`
are written by the generator.

## Build and test

With `S` = the skill's scripts folder (`../../scripts` from here):

```sh
$S/generate.sh .                                     # write the GB Studio project
$S/build.sh .                                        # -> build/rom/ClaudeAlbum.gbc
~/.chromatic-dev/venv/bin/python playthrough.py      # all four routes, screenshots in build/playtest
~/.chromatic-dev/venv/bin/python art.py build/art    # preview sheets of the art
```

## Soundtrack

| Piece | Where |
| --- | --- |
| Claude Album | Title, the last train, departures: the band's song, slow, for piano |
| Encore | The festival: the same song as they played it on stage |
| Warm Room | Noelle, the flat |
| Unsent | Iris, the platform, the gate |
| One Track | The endings: the song once more, as a music box |

## What it shows beyond the authoring guide

- **Large portraits.** A portrait is one 48x96 sprite. Each 8x16 cell of it
  uses one three-colour palette, chosen automatically (`art.to_sprite`); the
  generator prints a warning when a cell's colours do not fit. Expressions
  only redraw the two cells that hold the eyes and mouth. `make_game.portrait`
  writes the sprite's cells with a palette each.
- **Painted backgrounds.** Pictures are drawn freely and then forced into seven
  four-colour palettes by `art.quantize`, and registered with those palettes
  and a palette per tile (`make_game.background`) instead of leaving GB Studio
  to extract them. The two platform scenes pass their palettes by hand because
  they are crowded.
- **A custom font.** The dialogue font is variable width (about 26 characters
  a line), in three inks so each heroine's name has her colour. Text is
  wrapped by pixel width in `make_game.wrap`. Plain ASCII only.
- **Music from code.** `music.write_uge` writes hUGETracker version 6 files
  that GB Studio compiles like any other `.uge`.
- **Visual-novel staging.** Scenes are ordinary top-down scenes with an
  invisible player whose script never hands over control. Text boxes are six
  rows high and open instantly; choices are two-item menus.
