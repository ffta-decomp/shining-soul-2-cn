# Shining Soul II: C patches and ROM research

Two independent patches use the original **PGCG + suni007 Simplified Chinese
repair edition** as input. **Apply either patch directly to that baseline;
do not stack them.**

| Patch | Features | Status |
| --- | --- | --- |
| GEAR03 | Enemy HP bars, deterministic soul forging, second accessory slot | Specified emulator routes, native equipment and battery cold-load checks completed, with the boundaries below |
| Warehouse browser 05 | Browse existing characters' separate personal banks | Original-format cold boot, native UI transfers, ordinary save and fresh-core battery-only reload of both roles passed |

The browser excludes GEAR features and does not use the abandoned experimental
canonical shared-bank format. The original PGCG translation remains available
through separate comparison profiles.

Pinned baseline: 32 MiB, AU2J, SHA-256
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.

## GEAR03 evidence

Candidate ROM SHA-256:
`5812113d179fb1fd858ff30273a227249bf8fb2c64f4cb43eabb7b641f67200e`.

- A battery-free cold route reaches the first slime: 60/50/40 HP produces 24/20/16 filled pixels. Menu/resume/death paths were replayed.
- Actual forge buttons reproduce weapon +3 plus a level-2 soul becoming +5. Plain weapons, cancellation, overflow and invalid inputs were checked. Only the soul is consumed; the other 15 weapon bytes remain unchanged.
- Actual native equipment buttons place rings in both accessory slots. Native effect traces show both contributions. Native before/after saves were loaded in separate fresh emulator processes using only ROM and battery inputs; both equipment records and effects persist.
- The inventory reuses its native ACC caption. Soul activation and its HUD gauge are disabled; an existing soul record can be returned to the bag.

The committed soul-forging battery fixtures prove native save/cold persistence
on earlier forge02 ROM
`52b0b90b3129f078010dc1a50b2db231247034a0445a64660d86aff609621a93`.
GEAR03 now also has its own native-save/fresh-core verification: the writer
explicitly loads the matching battery, reuses the captured positive-result
CPU/RAM fixture, returns the weapon through actual buttons, and saves natively.
A new battery-only process retains +5, consumed soul, the other 15 weapon bytes,
400 gold and forging accumulator 20000. Its generated SAV SHA-256 is
`64a968a69ce363da71c4c2e1e771453d4c80c8f4dff4b90f986f933d8c71926d`;
the [manifest](tests/fixtures/soul-forge/manifest.json) records both evidence
histories. The original committed fixture pair remains unchanged.

Other maps, bosses, invisibility/blinking rules, every accessory, multiplayer
and physical hardware are not fully accepted. See [HP evidence](docs/emulator-testing.md),
[soul forging](docs/soul-forging-plan.md) and [second accessory](docs/soul-accessory.md).

## Independent warehouse browser

Candidate 05 ROM SHA-256:
`1bd3e33939d7c1d6df653cb3f88dbd531ef693d355ad746b90e91de61550e364`.

Each character retains its own native bank. L/R browses created owners and
unlocked pages; missing or invalid characters are unavailable. The design
preserves the native 64 KiB battery layout and writes only a foreign owner's
bank/checksum fields, preserving personal progress. A compact character-owned
context and lazy dirty caches avoid per-frame Flash reads. **An original-format two-character SAV passed fresh cold boot, native UI
transfers, ordinary save and separate battery-only cold loads of both roles.**
Only a controlled NPC callback and position setup were used to reach the full
native bank UI; transfers and saving used real buttons. Unrelated foreign
character bytes and sectors stayed identical. See [storage](docs/warehouse-browser.md)
and [native UI](docs/warehouse-browser-ui-analysis.md).

## Build

Requirements: Python 3, ARM-capable Clang and `arm-none-eabi-` GNU binutils.
Keep explicit ROM inputs and generated outputs outside this project. Output
directories must not exist.

```sh
python3 tools/build.py --mode patch \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-enhancements.json \
  --output-dir /path/to/new-gear-build

python3 tools/build.py --mode patch \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-warehouse-browser.json \
  --output-dir /path/to/new-browser-build

python3 -B -m unittest discover -s tests -v
python3 -B tools/generate_healthbar_tiles.py --check
```

The builder authenticates the input hash, reserved fill, original hook bytes,
write bounds and BPS replay. Baseline mode is byte-identical. Native functions
use typed ASM/BX bridges on ARM7TDMI. Outputs include ROM, BPS, ELF, disassembly
and provenance reports.

Retain the [structure analysis](docs/rom-structure.md),
[repair instruction audit](docs/repair-edition-diff.md),
[resource-control analysis](docs/repair-resource-analysis.md),
[pipeline](docs/patch-build-plan.md) and [feature status](docs/feature-requests.md).

No ROMs, extracted resources/fonts/text, captures, emulator states, RAM dumps
or built patches belong in Git or source archives. The owner explicitly
authorized generated test battery fixtures only under
[`tests/fixtures/soul-forge/`](tests/fixtures/soul-forge/README.md) and
[`tests/fixtures/soul-accessory/`](tests/fixtures/soul-accessory/README.md) and
[`tests/fixtures/warehouse-browser/`](tests/fixtures/warehouse-browser/README.md), with
provenance, controlled inputs and exact hashes. They contain no existing user
progress; preserve originals and test copies. Emulator persistence does not
establish physical cartridge or multiplayer acceptance.

The bank sidebar numbers are pages of the selected owner, not character slots.
The footer `2 Pam 1/2` identifies character 2, name Pam, page 1 of 2 unlocked
pages. A gray sidebar number may simply be unselected.
