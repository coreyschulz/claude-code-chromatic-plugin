# The handheld: detecting, streaming, flashing

All hardware actions go through `scripts/chromatic.mjs`, which wraps ModRetro's
closed-source `chromatic-cli` 1.2.1 (the same binary the official Codex plugin
bundles; its macOS arm64 SHA-256 is `37257304...370c70`). Raw CLI:
`node ~/.chromatic-dev/device/node_modules/@modretro/chromatic-cli/bin/chromatic-cli.cjs --help`.

Writing has a second route, `scripts/updater_flash.py`, for setups where the
CLI's write fails. See "The updater route" below.

## What must be true before any hardware action

- The handheld is connected with a data-capable USB-C cable **and its power
  switch is on**, with the cartridge inserted. Plugged in but off, the computer
  sees only the USB bridge chip (`GWU2X`, `33aa:0120`) and `devices` reports it
  under `unmatched` with `missing_counterpart`. Switched on, a second function
  appears (`Chromatic - Player 01`, `374e:0101`; the last digits are the player
  number) and `devices` lists it.
- **The Chromatic Firmware Updater app is not running.** It polls the same USB
  bridge and serial port. `chromatic.mjs` refuses to run while it is open. It
  is the user's app: ask before quitting it
  (`osascript -e 'tell application "ChromaticFirmwareUpdater" to quit'`).
- macOS needs no driver. Linux and Windows need `chromatic-cli install-drivers`
  run by the user (it changes system settings).

## How the handheld behaves

- Every operation loads a temporary FPGA image over the bridge, does its work,
  then restores the normal image. The handheld reboots and drops off USB for a
  few seconds afterwards. A second operation started in that window fails with
  `device.player_not_found` or a timeout. `chromatic.mjs` waits for the player
  to be listed steadily before each step; do the same if calling the CLI
  directly.
- `detect` therefore interrupts whatever game is running. Unsaved progress in
  that game is lost.
- `play` (the CLI's `live-demo`) emulates the ROM on the computer and streams
  picture and sound to the handheld. Nothing is written, Developer Mode is not
  needed, and it has been seen working on this setup. It shows how the game
  looks and feels on the real screen and buttons, not how the cartridge boots.

## Developer Mode

Writing a cartridge requires Developer Mode, a per-computer entitlement held on
ModRetro's server and tied to the machine. The user activates it in the
Chromatic Firmware Updater (Cmd-I on macOS, Ctrl-I on Windows) with the code
that came with the handheld, or by running `chromatic-cli activate` themselves.
Never ask for, type, store or search for the code. A write without activation
fails with `feature.developer_mode_required`: send the user to the updater and
do not retry until they say it is done.

## The Codex cartridge

`detect` on the rewritable cartridge that ships with the Codex / DevDay edition
reports flash `ISSI IS29GL032-70TLET-TR`, 4,194,304 bytes, 64 KiB sectors. Out
of the box it holds a GB Studio demo titled `OPENAI` (cartridge type
`MBC5+RUMBLE+RAM+BATTERY`, the same type GB Studio gives every game it builds).
ROMs up to 4 MiB fit. The CLI has no command to read a cartridge back to a
file, so nothing can be backed up before a write.

## What a flash does

`chromatic.mjs flash <rom> --confirm-erase [--via auto|cli|updater]`:

1. checks the ROM (extension, header and global checksums, size);
2. finds the handheld (exactly one, or `--player N`);
3. reads the cartridge and prints what is on it now;
4. waits for the handheld to come back, then writes by one of two routes;
5. confirms the result: the CLI route reads the header back and checks the
   title, the updater route reads every written bank back and compares it with
   the ROM.

Route `cli` runs `write-homebrew <rom> --expect-sha256 <digest> --player N`.
The CLI's own write goes: prepare (load the utility image), draw a "please
wait" picture on the handheld's screen, erase, program, verify.

Route `updater` runs `updater_flash.py` (next section).

Route `auto`, the default, uses the CLI. If the CLI fails in its `drawing`
phase, which is before anything is erased, and the updater route is set up, it
switches to that route, and on success records `updater` in
`~/.chromatic-dev/updater/preferred-route` so later flashes on this computer go
there directly. Delete that file, or pass `--via cli`, to try the CLI again.
Any other CLI failure is reported and left alone.

## The updater route

`updater_flash.py` does what the Chromatic Firmware Updater app does when a
person picks a homebrew ROM in its Cart Clinic, by calling the app's own Python
library (`libpyretro`) without the window:

1. asks ModRetro's feature service whether this computer has Developer Mode
   (the request the app makes at launch; it sends the machine id that the app's
   `user-service` helper produces) and refuses if not;
2. refuses a ROM whose SHA-1 is on ModRetro's published list of released games
   (the CLI makes this check; the app's homebrew path does not);
3. downloads the Cart Clinic image named in ModRetro's update manifest and loads
   it into the FPGA with the app's `openFPGALoader --cable gwu2x --write-sram`;
4. opens the handheld's serial port at 115200 baud and starts a `Session`;
5. shows the app's "loading" picture, erases each flash sector, writes each
   16 KiB bank (three tries, as the app does), then reads the whole game back
   and compares it with the ROM;
6. always restores the handheld with `openFPGALoader --reset`.

Requirements: macOS on Apple Silicon, the Chromatic Firmware Updater app
installed in `/Applications` (v1.7.5 was the version this was built against)
and not running, and `setup.sh apply updater`. That setup step downloads a
standalone Python 3.10, because the app's library is compiled for 3.10, and
unpacks the library from the installed app into `~/.chromatic-dev/updater/`.
Nothing of ModRetro's is stored in the skill. After the app updates itself,
`setup.sh doctor` reports `updater not set up`; run the setup step again. If a
new app version has moved things, the script fails before touching the
handheld with a message saying what it could not find.

Direct use, mostly for diagnosis (`PY=~/.chromatic-dev/py310/bin/python3.10`):

- `$PY -I updater_flash.py check [rom]` touches no hardware: setup, Developer
  Mode, released-title check.
- `$PY -I updater_flash.py probe` loads the utility image, reads the flash chip
  and cartridge header, restores the handheld. Writes nothing.
- `$PY -I updater_flash.py write <rom> --confirm-erase` is what `flash` calls.

Each prints one JSON result. A failed write says whether the cartridge was
touched. Unlike a CLI failure, an interrupted updater-route write is simply
repeated: every run erases and rewrites the whole cartridge.

Measured: a 128 KiB ROM writes and verifies in 6.4 seconds, about 25
seconds for the whole `flash` command including both handheld restarts.

## Errors

| Error | Meaning | What to do |
| --- | --- | --- |
| `missing_counterpart` under `unmatched` | Handheld is off | Ask the user to switch it on |
| `device.player_not_found` right after another operation | Handheld is still rebooting | Wait; `chromatic.mjs` already does |
| `feature.developer_mode_required` | This computer is not activated | User activates in the updater; do not retry before |
| `rom.released_title_denied` | The ROM matches a commercial game | Stop. Do not work around it |
| `flash.unsupported`, `cartridge.not_readable` | Not a supported rewritable cartridge, or dirty contacts | Ask the user to reseat or clean it |
| `flash.write_failed`, phase `drawing` | The CLI could not draw its picture; nothing erased | `flash` switches to the updater route by itself if that is set up; otherwise run `setup.sh apply updater` and flash again |
| `flash.write_failed`, any other phase | The CLI's write did not complete | Read `details.phase` and `causes` in the full result the script prints. Do not retry blind |

After any failed write, run `chromatic.mjs detect` to see what the cartridge
holds now. A failure in the `drawing` phase happens before anything is erased.

### Known failure: `flash.write_failed`, phase `drawing` (CLI route)

Seen in December 2026 on every one of six attempts on one setup: macOS 27.2 on
Apple Silicon, handheld firmware v4.6, CLI 1.2.1, an **Anduril edition**
Chromatic with the Codex cartridge in it (not the Codex edition handheld):

```
"details":{"phase":"drawing"},"causes":["Cart Clinic operation failed after 3
attempts without receiving an end-of-attempt fence", ..., "Chromatic player
bulk IN transfer timed out"]
```

The CLI loads the utility image, then gets no reply to the commands that draw
its "please wait" picture and gives up about 20 seconds in, before erasing.
On the handheld this looks like the game restarting, a black screen with no
picture, then the old game again. `detect` showed the cartridge unchanged
every time.

What is known:

- `detect` and `play` work, so the USB link, the bridge and the cartridge
  contacts are fine. The handheld is on a 480 Mb/s link.
- The CLI binary is byte-identical to the one in the official plugin.
- The CLI and the Firmware Updater app both download the same utility image
  (Cart Clinic v1.2, `cart_clinic_260820.fs`). The updater's own Cart Clinic
  check ran on the same handheld the same day: its log shows it setting the
  frame buffer repeatedly and reading all 256 banks. So the image can draw on
  that hardware; it is the CLI's draw step that gets no answer.
- Ruled out: the updater app being open, starting too soon after another
  operation, the ROM itself, and Developer Mode (it was active, and the error
  is not `feature.developer_mode_required`).
- Not ruled out: something specific to the CLI on that macOS version or that
  handheld edition; the cable or port. No public report of this failure was
  found at the time.

**What works instead:** the updater route. On that setup the ROM was first
written by hand in the Firmware Updater app, then `updater_flash.py` wrote and
verified it several times running, and `flash` picks that route by itself once
it has worked. Differences from the CLI that are visible in the app's code and
log:

- The app's write never waits on the picture. It listens for the drawing
  replies on the side and carries on erasing and writing. The CLI draws the
  whole picture first and will not erase until every drawing command is
  acknowledged.
- The app reaches the handheld through its serial port
  (`/dev/cu.usbmodem...`, 115200 baud); the CLI claims the USB interface itself
  and talks to the raw endpoints.
- Same utility image, same flash chip detection, same sector-by-sector erase,
  write and compare.

Why the CLI's drawing commands went unanswered on that setup is unknown.

If the updater route is not available (app not installed, another platform):
confirm with `detect` that the cartridge is unchanged, then have the user write
the ROM in the Firmware Updater app's Cart Clinic themselves. Reveal the ROM
with `open -R <rom>` and open the app with `open -a ChromaticFirmwareUpdater`.
Its log is `~/Library/Application Support/ChromaticFirmwareUpdater/modretro.log`
(look for `Finished writing homebrew ROM`); it also holds account identifiers
and activation details, so do not quote those lines.
