"""Write a ROM to a Chromatic cartridge the way the Chromatic Firmware Updater does.

The updater app's "Cart Clinic" homebrew write is a few steps of its own Python
library (libpyretro) driven by a window. This script drives the same library
without the window, in the same order:

  1. check Developer Mode with ModRetro's feature service (same request the app makes)
  2. load the Cart Clinic utility image into the handheld's FPGA (openFPGALoader)
  3. open the handheld's serial port and start a Cart Clinic session
  4. erase every flash sector, write each 16 KiB bank, compare what reads back
  5. restore the handheld's normal FPGA image

It needs the app installed (its library and openFPGALoader are used in place,
nothing of ModRetro's is copied into the skill) and `setup.sh apply updater`.
Run it with the Python 3.10 that setup installs:

  ~/.chromatic-dev/py310/bin/python3.10 -I updater_flash.py check [ROM]
  ~/.chromatic-dev/py310/bin/python3.10 -I updater_flash.py probe
  ~/.chromatic-dev/py310/bin/python3.10 -I updater_flash.py write ROM --confirm-erase

`check` touches no hardware. `probe` loads the utility image, reads the
cartridge header and restores the handheld; it writes nothing. Progress goes to
stderr, one JSON result to stdout. Exit status is 0 only on success.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import ssl
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(os.environ.get("CHROMATIC_HOME", Path.home() / ".chromatic-dev"))
APP = Path(os.environ.get("CHROMATIC_UPDATER_APP", "/Applications/ChromaticFirmwareUpdater.app"))
STATE = ROOT / "updater"
BUCKET = "https://s3.us-east-1.amazonaws.com/updates.modretro.com"
FEATURE_API = "https://7hcmw5socl.execute-api.us-east-1.amazonaws.com"
DEVELOPER_MODE = "mrupdater.cart-clinic:developer-mode"
PLAYER_VID = 0x374E
CABLE = "gwu2x"
BANK = 16384
WRITE_TRIES = 3


class Refused(Exception):
    """A precondition failed; nothing was done to the handheld."""


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


# ---- the updater app's own pieces -------------------------------------------

def app_library() -> Path:
    marker = STATE / "current"
    if not marker.is_file():
        raise Refused("The updater route is not set up. Run: setup.sh apply updater")
    path = Path(marker.read_text().strip())
    if not (path / "libpyretro" / "cartclinic").is_dir():
        raise Refused(f"The unpacked updater library is missing at {path}. Run: setup.sh apply updater")
    return path


def app_file(*candidates: str) -> Path:
    for relative in candidates:
        path = APP / "Contents" / relative
        if path.exists():
            return path
    raise Refused(f"{APP} does not contain {candidates[0]}. Is the Chromatic Firmware Updater installed?")


def openfpgaloader() -> Path:
    return app_file("Resources/lib/openFPGALoader/openFPGALoader", "Frameworks/lib/openFPGALoader/openFPGALoader")


def refuse_if_app_running() -> None:
    found = subprocess.run(["pgrep", "-f", "ChromaticFirmwareUpdater|MRUpdater"], capture_output=True, text=True)
    if found.stdout.strip():
        raise Refused("The Chromatic Firmware Updater app is running and holds the handheld's port. Quit it first.")


# ---- ModRetro's services -----------------------------------------------------

def fetch(url: str, headers: dict | None = None) -> bytes:
    context = ssl.create_default_context(cafile=str(app_file("Resources/certifi/cacert.pem", "Frameworks/certifi/cacert.pem")))
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=30, context=context) as response:
        return response.read()


def manifest() -> dict:
    import yaml
    return yaml.safe_load(fetch(f"{BUCKET}/apps/manifest.yaml"))["objects"]


def developer_mode_active() -> bool:
    """Ask the feature service which features this computer has, as the app does at launch."""
    helper = app_file("Resources/libpyretro/bin/darwin/arm64/user-service", "Resources/libpyretro/bin/darwin/x86_64/user-service")
    user = json.loads(subprocess.run([str(helper)], capture_output=True, text=True, check=True).stdout)
    headers = {"X-MR-User-Id": user["id"], "X-MR-OS-Platform": user["os"], "X-MR-OS-Architecture": user["cpu"],
               "Accept": "application/json"}
    if user.get("os_version"):
        headers["X-MR-Platform-Version"] = user["os_version"]
    features = json.loads(fetch(f"{FEATURE_API}/user/features", headers))
    return DEVELOPER_MODE in (features.get("feature_ids") or [])


def released_title(rom: bytes, objects: dict) -> bool:
    """True if the ROM is on ModRetro's list of released games (SHA-1 per line)."""
    entry = objects["GB/GBC Known IP List"]
    cache = STATE / "cache" / entry["filename"]
    if not cache.is_file() or hashlib.sha256(cache.read_bytes()).hexdigest() != entry["sha256"]:
        data = fetch(f"{BUCKET}/{entry['directory']}/{entry['filename']}")
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise Refused("The released-title list did not match its published checksum.")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    return hashlib.sha1(rom).hexdigest() in set(cache.read_text().split())


def cart_clinic_image(objects: dict) -> Path:
    entry = objects["Cart Clinic Firmware"]
    folder = STATE / "cache" / f"cartclinic-{entry['version']}"
    found = sorted(folder.glob("*.fs"))
    if len(found) == 1:
        return found[0]
    archive = zipfile.ZipFile(io.BytesIO(fetch(f"{BUCKET}/{entry['directory']}/{entry['filename']}")))
    names = [n for n in archive.namelist() if n.endswith(".fs") and "/" not in n and not n.startswith(".")]
    if len(names) != 1:
        raise Refused(f"Expected one .fs image in the Cart Clinic archive, found {names}")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / names[0]
    target.write_bytes(archive.read(names[0]))
    return target


# ---- the handheld ------------------------------------------------------------

def player_ports() -> list[str]:
    import serial.tools.list_ports as list_ports
    return [p.device for p in list_ports.comports() if p.vid == PLAYER_VID]


def wait_for_port(seconds: float) -> str:
    deadline = time.monotonic() + seconds
    while True:
        ports = player_ports()
        if len(ports) == 1:
            return ports[0]
        if time.monotonic() > deadline:
            raise RuntimeError(f"Expected one Chromatic serial port, found {ports or 'none'}")
        time.sleep(0.5)


def fpga(*args: str, timeout: int = 60) -> None:
    result = subprocess.run([str(openfpgaloader()), "--cable", CABLE, *args], capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        tail = (result.stdout + result.stderr).strip().splitlines()[-3:]
        raise RuntimeError(f"openFPGALoader {args[0]} failed: {' | '.join(tail)}")


class Screen:
    """The app's two-frame "loading" picture, redrawn at most once a second."""

    def __init__(self, session):
        from libpyretro.cartclinic.protocol.common import ChromaticBitmap
        self.session, self.frames, self.index, self.drawn = session, [], 0, 0.0
        for name in ("loading1.bmp", "loading2.bmp"):
            path = APP / "Contents/Resources/resources/img/cartclinic" / name
            if path.is_file():
                self.frames.append(ChromaticBitmap.from_bmp(str(path)))

    def tick(self, force: bool = False) -> None:
        if self.frames and (force or time.monotonic() - self.drawn > 1.0):
            self.session.set_frame_buffer(self.frames[self.index % len(self.frames)])
            self.index += 1
            self.drawn = time.monotonic()


@contextlib.contextmanager
def cart_clinic(image: Path):
    """Put the handheld in Cart Clinic mode, yield a session, always restore it."""
    import serial
    from libpyretro.cartclinic.comms import Session, Transport, TransportKind, Transporter
    from libpyretro.cartclinic.protocol import CmdId

    if len(player_ports()) != 1:
        raise Refused("Expected exactly one Chromatic, switched on and connected by USB.")
    log("loading the Cart Clinic image into the handheld...")
    session = handle = None
    try:
        fpga("--write-sram", "--skip-reset", str(image))
        time.sleep(5)
        handle = serial.Serial(port=wait_for_port(20), baudrate=115200, timeout=0.001)
        session = Session(Transporter(Transport(TransportKind.Serial, handle)))
        session.tporter.add_listener([CmdId.SetFrameBufferPixel])
        yield session
    finally:
        if session is not None:
            with contextlib.suppress(Exception):
                session.tporter.remove_listener([CmdId.SetFrameBufferPixel])
            with contextlib.suppress(Exception):
                session.tporter.stop()
        if handle is not None:
            with contextlib.suppress(Exception):
                handle.close()
        log("restoring the handheld...")
        with contextlib.suppress(Exception):
            fpga("--reset")
        with contextlib.suppress(Exception):
            wait_for_port(30)


def flash_facts(session) -> dict:
    detected, _ = session.detect_mr_cart()
    if not detected:
        raise RuntimeError("No ModRetro cartridge detected. Reseat the cartridge.")
    info = session.get_flash_type()
    if info is None:
        raise RuntimeError("Could not identify the cartridge's flash chip.")
    return {"info": info, "part": info.part_number, "vendor": info.vendor,
            "capacity_bytes": info.total_size_kb * 1024, "sector_bytes": info.sector_size_kb * 1024}


def header_of(bank0: bytes) -> dict:
    title = bytes(bank0[0x134:0x144]).split(b"\0")[0].decode("ascii", "replace").strip()
    return {"title": title, "cartridge_type_code": bank0[0x147], "global_checksum": (bank0[0x14E] << 8) | bank0[0x14F]}


def write_rom(session, rom: bytes, screen: Screen) -> dict:
    """The app's write loop: erase each sector as its first bank comes up, write, compare."""
    from libpyretro.cartclinic.protocol import CartFlashChip

    facts = flash_facts(session)
    info = facts.pop("info")
    banks_per_sector = facts["sector_bytes"] // BANK
    total_banks = facts["capacity_bytes"] // BANK
    game_banks = len(rom) // BANK
    if banks_per_sector == 0:
        raise RuntimeError("The flash chip reports sectors smaller than one bank.")
    if game_banks > total_banks:
        raise RuntimeError(f"The ROM ({len(rom)} bytes) does not fit the cartridge ({facts['capacity_bytes']} bytes).")
    small_boot_sectors = info.part_id in (CartFlashChip.Infineon_S29JL032J70, CartFlashChip.ESMT_EN29LV320CB)
    log(f"cartridge flash: {facts['vendor']} {facts['part']}, {total_banks} banks; writing {game_banks}")

    started = time.monotonic()
    for bank in range(total_banks):
        screen.tick()
        if bank % banks_per_sector == 0:
            if small_boot_sectors and bank == 0:
                for index in range(8):
                    if not session.erase_flash_sector(index, 8192):
                        raise RuntimeError(f"Erasing 8 KiB sector {index} failed")
            elif not session.erase_flash_sector(bank // banks_per_sector, banks_per_sector * BANK):
                raise RuntimeError(f"Erasing the sector at bank {bank} failed")
        if bank < game_banks:
            chunk = bytearray(rom[bank * BANK:(bank + 1) * BANK])
            if any(b != 0xFF for b in chunk):
                write_bank(session, bank, chunk)
            log(f"bank {bank + 1}/{game_banks} written")
    log("reading the game back...")
    readback = bytearray()
    for bank in range(game_banks):
        screen.tick()
        readback += session.read_bank(bank)
    if bytes(readback) != rom:
        offset = next(i for i, (a, b) in enumerate(zip(readback, rom)) if a != b)
        raise RuntimeError(f"Read-back differs from the ROM at offset {offset}")
    return {**facts, "banks_written": game_banks, "seconds": round(time.monotonic() - started, 1),
            "readback_sha256": hashlib.sha256(bytes(readback)).hexdigest()}


def write_bank(session, bank: int, chunk: bytearray) -> None:
    error = None
    for attempt in range(1, WRITE_TRIES + 1):
        try:
            readback = session.write_bank(bank, chunk)
            if bytes(readback) == bytes(chunk):
                return
            error = RuntimeError(f"bank {bank} read back differently after writing")
        except Exception as exc:  # the app retries the bank on any error
            error = exc
        log(f"bank {bank}: attempt {attempt}/{WRITE_TRIES} failed: {error}")
        time.sleep(0.1)
    raise RuntimeError(f"Bank {bank} could not be written: {error}")


# ---- commands ----------------------------------------------------------------

def load_rom(path: str, expect_sha256: str | None) -> bytes:
    rom = Path(path).read_bytes()
    if len(rom) < 2 * BANK or len(rom) % BANK:
        raise Refused(f"{path}: {len(rom)} bytes is not a whole number of 16 KiB banks.")
    digest = hashlib.sha256(rom).hexdigest()
    if expect_sha256 and digest != expect_sha256.lower():
        raise Refused(f"{path}: SHA-256 {digest} is not the expected {expect_sha256}.")
    return rom


def preflight(rom: bytes | None) -> dict:
    sys.path.append(str(app_library()))
    objects = manifest()
    if not developer_mode_active():
        raise Refused("Developer Mode is not active on this computer. Activate it in the Chromatic Firmware "
                      "Updater (Cmd-I) with the code that came with the handheld, then try again.")
    if rom is not None and released_title(rom, objects):
        raise Refused("This ROM is a released commercial game. Only your own homebrew can be written.")
    return objects


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="verify setup, Developer Mode and (optionally) a ROM; no hardware")
    check.add_argument("rom", nargs="?")
    sub.add_parser("probe", help="load the utility image, read the cartridge header, restore; writes nothing")
    write = sub.add_parser("write", help="erase the cartridge and write a ROM")
    write.add_argument("rom")
    write.add_argument("--confirm-erase", action="store_true", help="required: the cartridge's contents are replaced")
    write.add_argument("--expect-sha256")
    args = parser.parse_args()

    result: dict = {"operation": args.command, "ok": False}
    try:
        rom = load_rom(args.rom, getattr(args, "expect_sha256", None)) if getattr(args, "rom", None) else None
        if args.command == "write" and not args.confirm_erase:
            raise Refused("Writing replaces everything on the cartridge. Pass --confirm-erase once the user has asked for that.")
        objects = preflight(rom)
        result["developer_mode"] = True
        if args.command == "check":
            result.update(ok=True, updater_app=str(APP), cart_clinic=objects["Cart Clinic Firmware"]["version"])
            if rom is not None:
                result.update(rom_sha256=hashlib.sha256(rom).hexdigest(), released_title=False)
        else:
            refuse_if_app_running()
            image = cart_clinic_image(objects)
            with cart_clinic(image) as session:
                screen = Screen(session)
                screen.tick(force=True)
                if args.command == "probe":
                    facts = flash_facts(session)
                    facts.pop("info")
                    result.update(ok=True, flash=facts, header=header_of(session.read_bank(0)))
                else:
                    result["stage"] = "writing"
                    result.update(write_rom(session, rom, screen))
                    result.update(ok=True, header=header_of(rom))
                    result.pop("stage")
    except Refused as refusal:
        result.update(error=str(refusal), cartridge_touched=False)
    except Exception as exc:
        touched = result.get("stage") == "writing"
        result.update(error=f"{type(exc).__name__}: {exc}", cartridge_touched=touched)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
