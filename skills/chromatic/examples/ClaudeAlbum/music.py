"""music.py - the Claude Album soundtrack, written as hUGETracker (.uge v6) files.

Five original pieces, composed here as note data:

    theme    "Claude Album"      slow piano arrangement of the song the band wrote
    encore   "Encore"            the same song as they played it at the festival
    warm     "Warm Room"         Noelle, the apartment
    unsent   "Unsent"            Iris, the platform
    reprise  "One Track"         the song again, as a music box, for the endings

Rows are sixteenth notes: 16 rows to a bar, 64 rows (4 bars) to a pattern.
"""
from __future__ import annotations

import struct
from pathlib import Path

PITCH = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
EMPTY = 90


def note(name: str) -> int:
    """'C#5' -> hUGE note index (0 = 65 Hz, 24 = middle C)."""
    pc = PITCH[name[0]]
    rest = name[1:]
    while rest[0] in "#b":
        pc += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    index = pc + 12 * (int(rest) + 1) - 36
    if not 0 <= index <= 71:
        raise ValueError(f"note {name} is out of the Game Boy's range")
    return index


def line(score: str, inst: int, shift: int = 0, cut_rests: bool = False) -> list[tuple]:
    """'E5:6 D5:2 r:8' -> one cell per row. Bars may be separated with '|'."""
    rows: list[tuple] = []
    for bar_no, bar in enumerate(score.split("|")):
        start = len(rows)
        for token in bar.split():
            name, length = token.split(":")
            length = int(length)
            if name == "r":
                rows.append((EMPTY, 0, 0xE, 0) if cut_rests else (EMPTY, 0, 0, 0))
            else:
                rows.append((note(name) + shift, inst, 0, 0))
            rows.extend([(EMPTY, 0, 0, 0)] * (length - 1))
        if (len(rows) - start) % 16:
            raise ValueError(f"bar {bar_no + 1} is {len(rows) - start} rows long: {bar!r}")
    return rows


CHORDS = {"": (0, 4, 7), "m": (0, 3, 7)}


def chord(name: str) -> tuple[int, tuple]:
    """'Am3' -> (hUGE index of the root, intervals)."""
    root = name.rstrip("0123456789")
    octave = name[len(root):]
    quality = "m" if root.endswith("m") else ""
    root = root[:-1] if quality else root
    return note(root + octave), CHORDS[quality]


def arp(chords: str, inst: int, shape: list, step: int = 2) -> list[tuple]:
    """One bar per chord; `shape` lists chord degrees (0 root, 1 third, 2 fifth,
    +3 per octave, None for a rest), one every `step` rows."""
    rows: list[tuple] = []
    for name in chords.split():
        root, intervals = chord(name)
        for degree in shape:
            if degree is None:
                rows.append((EMPTY, 0, 0, 0))
            else:
                rows.append((root + intervals[degree % 3] + 12 * (degree // 3), inst, 0, 0))
            rows.extend([(EMPTY, 0, 0, 0)] * (step - 1))
        assert len(rows) % 16 == 0, name
    return rows


def bass(roots: str, inst: int, shape: str = "whole") -> list[tuple]:
    """The wave channel sounds an octave below the pulse channels, so roots are
    written at pitch and raised an octave here."""
    rows: list[tuple] = []
    for name in roots.split():
        n = note(name) + 24
        if shape == "whole":
            rows += [(n, inst, 0, 0)] + [(EMPTY, 0, 0, 0)] * 15
        elif shape == "half":
            rows += ([(n, inst, 0, 0)] + [(EMPTY, 0, 0, 0)] * 7) * 2
        elif shape == "pulse":          # root-root-fifth-root in quarters
            for offset in (0, 0, 7, 0):
                rows += [(n + offset, inst, 0, 0)] + [(EMPTY, 0, 0, 0)] * 3
        elif shape == "drive":          # straight eighths
            rows += ([(n, inst, 0, 0)] + [(EMPTY, 0, 0, 0)]) * 8
    return rows


def silence(bars: int) -> list[tuple]:
    return [(EMPTY, 0, 0, 0)] * (16 * bars)


def drums(bars: int, kick: int, snare: int, hat: int) -> list[tuple]:
    bar = []
    for row in range(16):
        if row in (0, 8, 10):
            bar.append((20, kick, 0, 0))
        elif row in (4, 12):
            bar.append((44, snare, 0, 0))
        elif row % 2 == 0:
            bar.append((58, hat, 0, 0))
        else:
            bar.append((EMPTY, 0, 0, 0))
    return bar * bars


# ---------------------------------------------------------------- writer --
def _short_string(text: str) -> bytes:
    raw = text.encode("ascii")[:255]
    return bytes([len(raw)]) + raw.ljust(255, b"\0")


def _subpattern() -> bytes:
    return b"\0" + struct.pack("<IIIIB", EMPTY, 0, 0, 0, 0) * 64


def _duty(name="", duty=2, volume=0, decay=0, length=None) -> bytes:
    """decay 1 (slowest) .. 7 (fastest); 0 holds the note."""
    return (struct.pack("<I", 0) + _short_string(name)
            + struct.pack("<IBB", 0 if length is None else 64 - length, 0 if length is None else 1, volume)
            + struct.pack("<IB", 1 if decay else 0, 8 - decay if decay else 0)
            + struct.pack("<III", 0, 0, 0) + bytes([duty])
            + struct.pack("<III", 0, 0, 0) + _subpattern())


def _wave(name="", level=1, wave=0) -> bytes:
    return (struct.pack("<I", 1) + _short_string(name)
            + struct.pack("<IBB", 0, 0, 0) + struct.pack("<IB", 0, 0)
            + struct.pack("<III", 0, 0, 0) + b"\0"
            + struct.pack("<III", level, wave, 0) + _subpattern())


def _noise(name="", volume=0, decay=0, length=None, short=False) -> bytes:
    return (struct.pack("<I", 2) + _short_string(name)
            + struct.pack("<IBB", 0 if length is None else 64 - length, 0 if length is None else 1, volume)
            + struct.pack("<IB", 1 if decay else 0, 8 - decay if decay else 0)
            + struct.pack("<III", 0, 0, 0) + b"\0"
            + struct.pack("<III", 0, 0, 1 if short else 0) + _subpattern())


TRIANGLE = list(range(16)) + list(range(15, -1, -1))
SOFT = [8, 10, 12, 13, 14, 15, 15, 15, 15, 15, 14, 13, 12, 10, 8, 6,
        4, 2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 6, 7]

DUTY = [
    dict(name="Piano", duty=2, volume=12, decay=2),       # 1
    dict(name="Keys soft", duty=1, volume=6, decay=5),    # 2
    dict(name="Music box", duty=0, volume=11, decay=4),   # 3
    dict(name="Lead", duty=2, volume=13, decay=1),        # 4
    dict(name="Rhythm guitar", duty=1, volume=8, decay=6),  # 5
    dict(name="Bell soft", duty=0, volume=5, decay=3),    # 6
    dict(name="Voice", duty=2, volume=10, decay=1),       # 7
    dict(name="Keys low", duty=2, volume=5, decay=3),     # 8
]
WAVE = [dict(name="Bass", level=2, wave=0), dict(name="Pad", level=3, wave=1), dict(name="Bass loud", level=1, wave=0)]
NOISE = [
    dict(name="Kick", volume=12, decay=6),
    dict(name="Snare", volume=10, decay=5),
    dict(name="Hat", volume=4, decay=7),
]
PIANO, KEYS, BOX, LEAD, GUITAR, BELL, VOICE, KEYS_LOW = range(1, 9)
BASS, PAD, BASS_LOUD = 1, 2, 3
KICK, SNARE, HAT = 1, 2, 3


def write_uge(path: Path, name: str, tempo: int, channels: list[list[tuple]]) -> None:
    length = max(len(c) for c in channels)
    length += -length % 64
    channels = [c + [(EMPTY, 0, 0, 0)] * (length - len(c)) for c in channels]
    out = struct.pack("<I", 6) + _short_string(name) + _short_string("Claude") + _short_string("Claude Album OST")
    out += b"".join(_duty(**DUTY[i]) if i < len(DUTY) else _duty() for i in range(15))
    out += b"".join(_wave(**WAVE[i]) if i < len(WAVE) else _wave() for i in range(15))
    out += b"".join(_noise(**NOISE[i]) if i < len(NOISE) else _noise() for i in range(15))
    waves = [TRIANGLE, SOFT] + [TRIANGLE] * 14
    out += b"".join(bytes(w) for w in waves)
    out += struct.pack("<IBI", tempo, 0, 0)
    orders = length // 64
    out += struct.pack("<I", orders * 4)
    for order in range(orders):
        for ch in range(4):
            out += struct.pack("<I", order * 4 + ch)
            for n, inst, fx, param in channels[ch][order * 64:(order + 1) * 64]:
                out += struct.pack("<IIIIB", n, inst, 0, fx, param)
    for ch in range(4):
        out += struct.pack("<I", orders + 1)
        out += b"".join(struct.pack("<I", order * 4 + ch) for order in range(orders))
        out += struct.pack("<I", 0)
    out += struct.pack("<I", 0) * 16
    path.write_bytes(out)


# ------------------------------------------------------------- the songs --
# The band's one song. F G Em Am / Dm G C C, then F G Em Am / Dm E Am Am.
THEME_A = ("E5:6 D5:2 C5:4 A4:4 | B4:6 C5:2 D5:8 | G5:6 E5:2 D5:4 B4:4 | C5:4 B4:2 A4:10 |"
           "F5:6 E5:2 D5:4 A4:4 | D5:6 E5:2 D5:4 B4:4 | E5:4 D5:2 C5:10 | r:8 A4:4 B4:4")
THEME_B = ("C5:4 F5:4 A5:6 G5:2 | G5:8 F5:2 E5:2 D5:4 | E5:4 B4:4 G5:6 E5:2 | E5:4 C5:4 A4:8 |"
           "D5:4 F5:4 A5:6 F5:2 | G#5:6 E5:2 B4:8 | C5:4 B4:4 A4:8 | r:16")
THEME_CHORDS_A = "F3 G3 Em3 Am3 Dm3 G3 C3 C3"
THEME_CHORDS_B = "F3 G3 Em3 Am3 Dm3 E3 Am3 Am3"
THEME_ROOTS_A = "F2 G2 E2 A2 D2 G2 C3 C3"
THEME_ROOTS_B = "F2 G2 E2 A2 D2 E2 A2 A2"
ROLL = [0, 2, 3, 4, 5, 4, 3, 2]


def theme():
    melody = line(THEME_A + "|" + THEME_B, PIANO)
    keys = arp(THEME_CHORDS_A + " " + THEME_CHORDS_B, KEYS, ROLL)
    low = bass(THEME_ROOTS_A + " " + THEME_ROOTS_B, BASS)
    return 12, [melody, keys, low, silence(16)]


def encore():
    melody = line(THEME_A + "|" + THEME_B, LEAD)
    chug = arp(THEME_CHORDS_A + " " + THEME_CHORDS_B, GUITAR, [0, 2, 3, 2, 0, 2, 3, 2])
    low = bass(THEME_ROOTS_A + " " + THEME_ROOTS_B, BASS_LOUD, "drive")
    return 6, [melody, chug, low, drums(16, KICK, SNARE, HAT)]


def reprise():
    melody = line(THEME_A + "|" + THEME_B, BOX, shift=12)
    answer = arp(THEME_CHORDS_A + " " + THEME_CHORDS_B, BELL, [3, None, 4, None, 5, None, 4, None])
    low = silence(8) + bass(THEME_ROOTS_B, PAD)
    return 14, [melody, answer, low, silence(16)]


def warm():
    a = ("E5:4 G5:4 E5:4 C5:4 | D5:6 E5:2 D5:4 B4:4 | C5:4 E5:4 C5:4 A4:4 | B4:8 G4:4 B4:4 |"
         "A4:4 C5:4 F5:6 E5:2 | E5:4 G5:4 C5:8 | D5:4 F5:4 A5:4 F5:4 | G5:8 D5:4 B4:4")
    b = ("G5:6 E5:2 C5:4 E5:4 | G5:6 D5:2 B4:8 | A5:6 E5:2 C5:4 E5:4 | G5:8 E5:4 B4:4 |"
         "F5:4 A5:4 C6:6 A5:2 | G5:4 E5:4 C5:8 | F5:4 E5:4 D5:4 F5:4 | D5:8 B4:4 G4:4")
    chords = "C3 G3 Am3 Em3 F3 C3 Dm3 G3"
    roots = "C3 B2 A2 E2 F2 E2 D2 G2"
    melody = line(a + "|" + b, PIANO)
    keys = arp(chords + " " + chords, KEYS, [0, 3, 2, 3, 4, 3, 2, 3])
    low = bass(roots + " " + roots, BASS, "half")
    return 9, [melody, keys, low, silence(16)]


def unsent():
    a = ("A4:8 D5:8 | F5:12 D5:4 | Bb4:8 D5:4 G5:4 | E5:12 C#5:4 |"
         "F5:8 A5:8 | G5:4 F5:4 D5:8 | E5:8 G5:4 E5:4 | E5:8 C#5:8")
    b = ("D5:12 E5:4 | F5:8 Bb5:8 | A5:4 G5:4 D5:8 | C#5:16 |"
         "D5:4 F5:4 A5:8 | Bb5:8 A5:4 F5:4 | G5:8 E5:8 | A4:8 C#5:4 E5:4")
    chords = "Dm3 Bb2 Gm3 A2 Dm3 Bb2 C3 A2"
    roots = "D2 Bb2 G2 A2 D2 Bb2 C3 A2"
    melody = line(a + "|" + b, VOICE)
    keys = arp(chords + " " + chords, KEYS_LOW, [0, 2, 3, 4], step=4)
    low = bass(roots + " " + roots, PAD)
    return 13, [melody, keys, low, silence(16)]


SONGS = {
    "Claude Album": theme,
    "Encore": encore,
    "Warm Room": warm,
    "Unsent": unsent,
    "One Track": reprise,
}


def write_all(folder: Path) -> dict[str, str]:
    """Write every song; returns {title: filename}."""
    folder.mkdir(parents=True, exist_ok=True)
    files = {}
    for title, build in SONGS.items():
        tempo, channels = build()
        filename = title.lower().replace(" ", "_") + ".uge"
        write_uge(folder / filename, title, tempo, channels)
        files[title] = filename
    return files


if __name__ == "__main__":
    import sys
    print(write_all(Path(sys.argv[1])))
