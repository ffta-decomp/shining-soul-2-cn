# Native emulator testing

The test runner uses an explicit, already built mGBA static library. It does
not launch or control a shared GUI emulator, rebuild a dependency, discover
saves, or modify the input ROM. All binaries, saves, states, memory dumps and
captures must be written outside this source project.

## Build the command probe

```sh
python3 tools/build_native_probe.py \
  --mgba-include /explicit/mgba/include \
  --mgba-generated-include /explicit/mgba-build/include \
  --mgba-library /explicit/mgba-build/libmgba.a \
  --output-dir /external/probe-build
```

The build report records source, compiler, emulator library, headers, compiler
arguments and final probe hashes. The command driver supports bounded ordinary
button events, explicit state loading/saving, framebuffer and memory captures,
and instruction-address register tracing. Memory writes are available for
investigation but are not used by the checked-in replay routes.

## Cold-boot route

```sh
python3 tools/native_replay.py \
  --probe /external/probe-build/native-probe \
  --rom /explicit/fixed-sc.gba \
  --route tests/replays/initial-slime.json \
  --core-library /explicit/mgba-build/libmgba.a \
  --output-dir /external/cold-baseline
```

This route starts without an input save or state, selects the default Warrior
Alex, skips the initial movie through normal Start input and reaches the first
forest slime. The original fixed Simplified Chinese ROM was validated over
12,529 frames. The `enemy-full`, `enemy-hit-1` and `enemy-hit-2` snapshots have
native enemy HP 60, 50 and 40 respectively, with maximum HP 60. These are natural
combat outcomes, without memory writes.

The exact Japanese-ROM layout was checked independently from the European
decompilation: enemy pool pointer `0x030057B4`, active mask `0x030057BC`, actor
stride `0x454`, current HP at actor `+0x5C`, maximum HP at `+0x1D6`. The initial
slime actor is `0x020076E0` in this route. Do not reuse European cheat addresses.

## Paired and negative cases

Use `tests/replays/paired-hit.json` with an explicitly selected `enemy-hit-1.ss1`
to compare the same pre-hit scene on baseline and candidate. It captures HP
50 followed by a natural hit to 42. The extra one-frame pre-hit capture changes
the native RNG timing relative to the uninterrupted cold route, so its damage
is 8 rather than 10. State input identity is recorded separately
from the candidate ROM identity. This paired test does not replace cold boot.

Use `tests/replays/menu-resume.json` with the explicit `enemy-hit-2.ss1` to open
the action ring, enter the status screen, return to the field and defeat the
slime. The active mask remains 1 briefly after current HP becomes 0; overlays
must check current HP as well as the mask. The status screen hides world actors;
the action ring leaves them visible.

Every replay report pins the selected ROM, driver, driver and replay sources,
route, command stream, optional input state and optional emulator library.
Captured PNGs are native 240 by 160 frames; state, EWRAM, IWRAM, OAM, display
registers, OBJ palette and OBJ VRAM are available for pixel and memory checks.
The runner reports a capture rather than declaring gameplay acceptance: the
review must still verify expected HP values, bar width and placement, menu
suppression, enemy death and the exact candidate hash.

## Accepted prototype 03

Candidate ROM SHA-256:
`0ab13ade156f964f998d0c631950a0996fa85e94f0e22016451c6afb1fbfe826`.
Payload size is 3,752 bytes; 2,247 bytes differ from the pinned repair image.
The only writes are the eight-byte frame hook and the payload at `0x01000100`.
Existing repair fragments remain byte-identical. A second build reproduced
payload, ROM and BPS bytes exactly.

| Native case | Observed result |
| --- | --- |
| Cold start, 12,529 frames | Baseline and candidate enemy HP are both 60, 50, 40; max stays 60 |
| Full/damaged bar | Green fill is 24, 20, 16 pixels wide, each three rows high |
| Scene preservation | Each combat capture changes exactly 130 pixels, all inside the 26x5 bar rectangle |
| Paired pre-hit state | Both baseline and candidate take the natural 50-to-42 hit |
| Status menu | No bar; candidate framebuffer is byte-identical to baseline |
| Field return | Bar reappears with the same current/max HP |
| Natural death | HP reaches zero; no bar; framebuffer equals baseline |
| Emulator logs | No stderr output on the three accepted replay routes |

The native action ring can cover part of the bar, preserving native UI draw
ordering. The first frame after loading an explicit baseline state can still
show that state's prior OAM/upload pipeline; cold-start and settled paired
frames provide acceptance evidence.

Private reports are under the owner's external analysis directory:
`cold-route-candidate03/report.json`, `paired-candidate03/report.json`,
`menu-candidate03/report.json` and `candidate03-runtime-check.json`.
The selected probe/core/source/route/state identities are recorded there.

The prototype borrows palette 8's observed green/dark colors without modifying
palette RAM. It skips drawing if a scene replaces those colors. Other maps,
bosses, actor invisibility/spawn blinking, physical cartridge behavior, battery
reload and multiplayer are not accepted by these tests.

## Battery persistence and controlled fixtures

A `.ss1` RAM snapshot is not a battery image in this command driver. Every
separate invocation that continues a saved fixture must explicitly pass the
corresponding `--save-in` battery, even when it also loads a state. Otherwise
Flash contents can revert while RAM appears correct. Input batteries are copied
into an isolated backing store before reset; original files are never edited.

Persistence acceptance uses the native in-game save command followed by a new
emulator process loading only the exact candidate ROM and resulting battery.
No state or memory writes are allowed during that cold-load check. Manifests
record candidate/core/driver identities and distinguish setup injections, native
button transactions, battery writers and cold readers. The authorized fixture
index is [here](../tests/fixtures/README.md).

The probe also exposes bounded `untilpc`, register substitution and `watchmem`
commands for explicitly controlled investigations. A directly invoked native
menu initializer is not evidence of natural NPC navigation or correct UI setup.
Reports must identify that boundary and independently inspect final native
frames before claiming visual acceptance.

The warehouse browser increases the character heap allocation. Never load an
unpatched-ROM memory snapshot into it as a compatibility test; start with an
original-format battery in a fresh core. The runtime rejects undersized legacy
character allocations before touching its appended context.
