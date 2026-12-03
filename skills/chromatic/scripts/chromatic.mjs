#!/usr/bin/env node
// ROM inspection and ModRetro Chromatic hardware actions.
//
//   chromatic.mjs info <rom>                       header, size, SHA-256, checks
//   chromatic.mjs devices                          list attached Chromatics
//   chromatic.mjs detect [--player N]              read the inserted cartridge (resets the running game)
//   chromatic.mjs flash <rom> --confirm-erase [--player N] [--via auto|cli|updater]
//                                                  write the ROM to the cartridge, verify, reboot
//   chromatic.mjs play <rom> [--seconds 60] [--player N]
//                                                  run the ROM on this computer, streamed to the handheld
//   chromatic.mjs reset [--player N]               reboot the handheld
//
// Hardware actions go through ModRetro's own chromatic-cli (installed by
// setup.sh). Writing needs Developer Mode, which is activated per computer in
// the official Chromatic Firmware Updater app, never here.
//
// flash has two routes. "cli" is chromatic-cli's write-homebrew. "updater" is
// updater_flash.py, which drives the library inside the installed Firmware
// Updater app (setup.sh apply updater). "auto" uses the CLI and, if that fails
// in its drawing phase (before anything is erased), switches to the updater
// route and remembers that choice for this computer.

import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import os from "node:os";
import path from "node:path";

const ROOT = process.env.CHROMATIC_HOME || path.join(os.homedir(), ".chromatic-dev");
const CLI = path.join(ROOT, "device/node_modules/@modretro/chromatic-cli/bin/chromatic-cli.cjs");
const CART_FLASH_BYTES = 4 * 1024 * 1024;
const PY310 = path.join(ROOT, "py310/bin/python3.10");
const UPDATER_SCRIPT = path.join(path.dirname(fileURLToPath(import.meta.url)), "updater_flash.py");
const UPDATER_READY = path.join(ROOT, "updater/current");
const ROUTE_FILE = path.join(ROOT, "updater/preferred-route");

const CART_TYPES = {
  0x00: "ROM only", 0x01: "MBC1", 0x02: "MBC1+RAM", 0x03: "MBC1+RAM+battery",
  0x19: "MBC5", 0x1a: "MBC5+RAM", 0x1b: "MBC5+RAM+battery",
  0x1c: "MBC5+rumble", 0x1d: "MBC5+rumble+RAM", 0x1e: "MBC5+rumble+RAM+battery",
  0x0f: "MBC3+timer+battery", 0x10: "MBC3+timer+RAM+battery", 0x11: "MBC3", 0x12: "MBC3+RAM", 0x13: "MBC3+RAM+battery",
};
const RAM_SIZES = { 0: 0, 1: 2, 2: 8, 3: 32, 4: 128, 5: 64 };

function fail(message) {
  console.error(`error: ${message}`);
  process.exit(1);
}

function romInfo(file) {
  if (!existsSync(file)) fail(`no such ROM: ${file}`);
  const full = path.resolve(file);
  if (!statSync(full).isFile()) fail(`not a file: ${full}`);
  if (!/\.(gb|gbc)$/i.test(full)) fail("ROM must end in .gb or .gbc");
  const rom = readFileSync(full);
  if (rom.length < 0x150) fail("file is too small to be a Game Boy ROM");

  let headerSum = 0;
  for (let i = 0x134; i <= 0x14c; i++) headerSum = (headerSum - rom[i] - 1) & 0xff;
  let globalSum = 0;
  for (let i = 0; i < rom.length; i++) if (i !== 0x14e && i !== 0x14f) globalSum = (globalSum + rom[i]) & 0xffff;

  const cgb = rom[0x143];
  const titleEnd = cgb & 0x80 ? 0x143 : 0x144;
  const sizeCode = rom[0x148];
  const info = {
    path: full,
    title: rom.subarray(0x134, titleEnd).toString("latin1").replace(/\0.*$/s, "").trim(),
    sizeBytes: rom.length,
    sha256: createHash("sha256").update(rom).digest("hex"),
    color: cgb === 0xc0 ? "Game Boy Color only" : cgb === 0x80 ? "Game Boy + Color" : "Game Boy (mono)",
    cartridge: CART_TYPES[rom[0x147]] || `type 0x${rom[0x147].toString(16)}`,
    ramKiB: RAM_SIZES[rom[0x149]] ?? "?",
    problems: [],
  };
  if (sizeCode > 8 || rom.length !== 32768 << sizeCode) info.problems.push("file size does not match the header's ROM size");
  if (headerSum !== rom[0x14d]) info.problems.push("header checksum is wrong (the console will refuse to boot it)");
  if (globalSum !== ((rom[0x14e] << 8) | rom[0x14f])) info.problems.push("global checksum is wrong");
  if (rom.length > CART_FLASH_BYTES) info.problems.push("larger than the 4 MiB Codex cartridge");
  return info;
}

function printInfo(info) {
  console.log(`rom        ${info.path}`);
  console.log(`title      ${info.title || "(none)"}`);
  console.log(`size       ${info.sizeBytes} bytes (${info.sizeBytes / 1024} KiB)`);
  console.log(`sha256     ${info.sha256}`);
  console.log(`system     ${info.color}`);
  console.log(`cartridge  ${info.cartridge}, ${info.ramKiB} KiB save RAM`);
  for (const problem of info.problems) console.log(`PROBLEM    ${problem}`);
}

/** Run one chromatic-cli operation and return its JSON envelope. */
function vendor(operation, args = [], { stream = false } = {}) {
  if (!existsSync(CLI)) fail(`chromatic-cli is not installed; run setup.sh apply device`);
  const run = spawnSync(process.execPath, [CLI, operation, ...args, "--format", "json", "--yes"], {
    encoding: "utf8", maxBuffer: 16 * 1024 * 1024, stdio: ["ignore", "pipe", stream ? "inherit" : "pipe"],
  });
  let envelope;
  try {
    envelope = JSON.parse(run.stdout.trim().split("\n").pop());
  } catch {
    envelope = { ok: false, error: { code: "unparsed", message: (run.stdout + (run.stderr || "")).trim() || `exit ${run.status}` } };
  }
  return envelope;
}

function explain(envelope) {
  const error = envelope.error || {};
  const code = error.code || "";
  let hint = "";
  if (/developer_mode/.test(code) || /developer mode/i.test(error.message || "")) {
    hint = "\nDeveloper Mode is not active on this computer. Open the Chromatic Firmware Updater app, press Cmd-I, and enter the activation code that came with the handheld. Then run this again.";
  }
  return `${code ? `${code}: ` : ""}${error.message || JSON.stringify(envelope)}${hint}`;
}

/** ModRetro's updater app polls the same USB bridge and serial port and makes writes fail. */
function refuseIfUpdaterRunning() {
  const probe = spawnSync("pgrep", ["-f", "ChromaticFirmwareUpdater|MRUpdater"], { encoding: "utf8" });
  if (probe.status === 0 && probe.stdout.trim()) {
    fail("the Chromatic Firmware Updater app is open and is using the handheld's USB connection. Quit it (ask the user first), then run this again.");
  }
}

function pickPlayer(requested) {
  refuseIfUpdaterRunning();
  // The handheld may be mid-reboot from a previous operation; give it a moment.
  let listing = vendor("list-devices");
  for (let tries = 0; tries < 10 && listing.ok && !listing.result.devices.length; tries++) {
    sleep(1000);
    listing = vendor("list-devices");
  }
  if (!listing.ok) fail(explain(listing));
  const { devices = [], unmatched = [] } = listing.result;
  if (!devices.length) {
    const bridge = unmatched.some((u) => u.function === "gwu2x");
    fail(bridge
      ? "the Chromatic's USB bridge is visible but the handheld is not. Switch the Chromatic on (cartridge inserted) and try again."
      : "no Chromatic found. Connect it with a data-capable USB-C cable and switch it on.");
  }
  const players = devices.map((d) => d.player ?? d.player_number ?? d.player_id);
  if (requested !== undefined) {
    if (!players.includes(requested)) fail(`player ${requested} is not attached (found: ${players.join(", ")})`);
    return requested;
  }
  if (devices.length > 1) fail(`several Chromatics attached (players ${players.join(", ")}); pass --player N`);
  return players[0];
}

function sleep(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

/**
 * Every hardware operation ends with the handheld reloading its FPGA and
 * dropping off USB for a few seconds. Starting the next operation in that
 * window fails ("player not found", or a write that times out), so wait until
 * the player has been listed on several polls in a row.
 */
function waitForPlayer(player, seconds = 40, required = true) {
  let steady = 0;
  for (let waited = 0; waited < seconds; waited++) {
    sleep(1000);
    const listing = vendor("list-devices");
    const present = listing.ok && listing.result.devices.some((d) => d.player === player);
    steady = present ? steady + 1 : 0;
    if (steady >= 4) return;
  }
  if (!required) return;
  fail(`player ${player} did not come back on USB within ${seconds}s. Check the cable and that the handheld is on.`);
}

function option(args, name) {
  const index = args.indexOf(name);
  if (index === -1) return undefined;
  const value = args[index + 1];
  args.splice(index, 2);
  return value;
}

function flag(args, name) {
  const index = args.indexOf(name);
  if (index === -1) return false;
  args.splice(index, 1);
  return true;
}

const updaterReady = () => existsSync(PY310) && existsSync(UPDATER_READY);

// Write through the Firmware Updater app's library. It reads every written
// bank back and compares it with the ROM, so success means a verified write.
function updaterWrite(info, player) {
  const run = spawnSync(PY310, ["-I", UPDATER_SCRIPT, "write", info.path, "--confirm-erase", "--expect-sha256", info.sha256],
    { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"], timeout: 30 * 60 * 1000 });
  let result;
  try { result = JSON.parse(run.stdout); } catch { result = { ok: false, error: `no result from updater_flash.py (exit ${run.status})` }; }
  if (!result.ok) {
    console.error(`write failed: ${result.error}`);
    console.error(result.cartridge_touched
      ? "The write had started: the cartridge is probably incomplete. Run the same command again to rewrite it."
      : "Nothing was written to the cartridge.");
    process.exit(1);
  }
  if (result.readback_sha256 !== info.sha256) fail(`read-back hash ${result.readback_sha256} does not match the ROM`);
  console.log(`cartridge after: "${result.header.title}", ${result.banks_written} banks written in ${result.seconds}s, read-back matches the ROM`);
  waitForPlayer(player, 40, false); // let the handheld finish restarting; the write is already verified
}

const [command, ...args] = process.argv.slice(2);
const playerArg = option(args, "--player");
const requestedPlayer = playerArg === undefined ? undefined : Number(playerArg);
const playerArgs = (player) => (player === undefined || player === null ? [] : ["--player", String(player)]);

switch (command) {
  case "info": {
    const info = romInfo(args[0] || fail("usage: chromatic.mjs info <rom>"));
    printInfo(info);
    process.exit(info.problems.length ? 1 : 0);
    break;
  }
  case "devices": {
    const listing = vendor("list-devices");
    console.log(JSON.stringify(listing.ok ? listing.result : listing, null, 2));
    process.exit(listing.ok && listing.result.devices.length ? 0 : 1);
    break;
  }
  case "detect": {
    const player = pickPlayer(requestedPlayer);
    const result = vendor("detect-cart", ["--all", ...playerArgs(player)]);
    if (!result.ok) fail(explain(result));
    console.log(JSON.stringify(result.result, null, 2));
    break;
  }
  case "reset": {
    const player = pickPlayer(requestedPlayer);
    const result = vendor("reset-device", playerArgs(player));
    if (!result.ok) fail(explain(result));
    console.log("handheld reset");
    break;
  }
  case "play": {
    const seconds = option(args, "--seconds") || "60";
    const info = romInfo(args[0] || fail("usage: chromatic.mjs play <rom> [--seconds N]"));
    if (info.problems.length) { printInfo(info); fail("fix the ROM problems first"); }
    const player = pickPlayer(requestedPlayer);
    console.log(`streaming ${info.title} to player ${player} for ${seconds}s (cartridge is not written)`);
    const result = vendor("live-demo", [info.path, "--expect-sha256", info.sha256, "--duration", seconds, "--no-save", ...playerArgs(player)], { stream: true });
    if (!result.ok) fail(explain(result));
    console.log("live demo finished");
    break;
  }
  case "flash": {
    const confirmed = flag(args, "--confirm-erase");
    const requestedRoute = option(args, "--via") || "auto";
    if (!["auto", "cli", "updater"].includes(requestedRoute)) fail("--via must be auto, cli or updater");
    const info = romInfo(args[0] || fail("usage: chromatic.mjs flash <rom> --confirm-erase [--via auto|cli|updater]"));
    printInfo(info);
    if (info.problems.length) fail("fix the ROM problems first");
    if (!confirmed) {
      fail("flashing erases the game on the cartridge, its saves may be lost, and no backup is made. " +
        "Re-run with --confirm-erase once the user has agreed to that.");
    }
    const player = pickPlayer(requestedPlayer);

    const before = vendor("detect-cart", ["--all", ...playerArgs(player)]);
    if (!before.ok) fail(`could not read the cartridge before writing: ${explain(before)}`);
    const header = before.result?.cartridge?.header || {};
    console.log(`cartridge before: "${header.title}" (${header.cartridge_type}, checksum ${header.global_checksum})`);

    waitForPlayer(player);
    let route = requestedRoute;
    if (route === "updater" && !updaterReady()) fail("the updater route is not set up: run setup.sh apply updater");
    if (route === "auto") {
      const remembered = existsSync(ROUTE_FILE) ? readFileSync(ROUTE_FILE, "utf8").trim() : "";
      route = remembered === "updater" && updaterReady() ? "updater" : "cli";
      if (route === "updater") console.log("using the updater route (chromatic-cli's write failed on this computer before; --via cli to try it again)");
    }
    if (route === "updater") {
      console.log(`writing to player ${player} through the Firmware Updater's library...`);
      updaterWrite(info, player);
      console.log(`FLASHED ${info.title} (${info.sha256.slice(0, 12)}...) to player ${player}`);
      break;
    }
    console.log(`writing to player ${player}...`);
    const write = vendor("write-homebrew", [info.path, "--expect-sha256", info.sha256, ...playerArgs(player)], { stream: true });
    if (!write.ok) {
      console.error(`write failed: ${explain(write)}`);
      console.error(`full result: ${JSON.stringify(write)}`);
      // The drawing phase comes before any erase, so the cartridge is untouched
      // and the other route can safely take over. Any other failure is left alone.
      const drawing = write.error?.code === "flash.write_failed" && write.error?.details?.phase === "drawing";
      if (drawing && requestedRoute === "auto" && updaterReady()) {
        console.log("chromatic-cli stopped before erasing (drawing phase). Switching to the updater route.");
        waitForPlayer(player);
        updaterWrite(info, player);
        mkdirSync(path.dirname(ROUTE_FILE), { recursive: true });
        writeFileSync(ROUTE_FILE, "updater\n");
        console.log(`FLASHED ${info.title} (${info.sha256.slice(0, 12)}...) to player ${player}`);
        break;
      }
      if (drawing) {
        console.error("This failure happens before anything is erased. The updater route usually works where this one " +
          "does not: run setup.sh apply updater, then flash again.");
      } else {
        console.error("The cartridge contents are now uncertain. Do not retry blindly; read the error above.");
      }
      process.exit(1);
    }
    console.log(`write result: ${JSON.stringify(write.result)}`);

    // Read the cartridge back; the handheld reboots into the game afterwards.
    waitForPlayer(player);
    const after = vendor("detect-cart", ["--all", ...playerArgs(player)]);
    const now = after.ok ? after.result?.cartridge?.header || {} : {};
    if (!after.ok) {
      console.log(`wrote the ROM but could not read the cartridge back: ${explain(after)}`);
    } else if (now.title !== info.title || now.header_checksum !== "valid") {
      console.log(`WARNING cartridge reads back as "${now.title}" (header ${now.header_checksum}); expected "${info.title}"`);
      process.exit(1);
    } else {
      console.log(`cartridge after: "${now.title}" (${now.cartridge_type}, checksum ${now.global_checksum}), header valid`);
    }
    console.log(`FLASHED ${info.title} (${info.sha256.slice(0, 12)}...) to player ${player}`);
    break;
  }
  default:
    console.error("usage: chromatic.mjs info|devices|detect|flash|play|reset ...");
    process.exit(1);
}
