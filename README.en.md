# Shining Soul II: C patches and ROM research

Standalone freestanding C/ASM patch builder and an initial enemy-health-bar
prototype for the pinned **PGCG + suni007 Simplified Chinese repair edition**
(32 MiB, AU2J). The original PGCG translation has a separate comparison profile.

Bars use native current/max HP and the existing OAM/tile-upload lifecycle.
Natural first-slime combat reproduced 60/50/40 HP with 24/20/16 filled pixels.
Status menus and death suppress the bar; returning to the field restores it.
Other maps, bosses, invisibility/blinking rules, multiplayer and hardware are
not yet validated. See [native bindings](docs/enemy-hp-trace.md) and
[emulator evidence](docs/emulator-testing.md).

Requirements: Python 3, ARM-capable Clang and `arm-none-eabi-` GNU binutils.
Keep explicit ROM inputs and all generated outputs outside this project.
Output directories must not exist.

```sh
python3 tools/build.py --mode patch \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-healthbar.json \
  --output-dir /path/to/new-healthbar-build

python3 tools/build.py --mode baseline \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc.json \
  --output-dir /path/to/new-baseline-build

python3 -B -m unittest discover -s tests -v
python3 -B tools/generate_healthbar_tiles.py --check
```

The builder authenticates the input SHA-256, checks reserved fill/original hook
bytes, prevents overlapping writes and verifies BPS replay. Baseline mode is
byte-identical. Numeric `bindings` are data symbols only; native function calls
need correctly typed ASM/BX bridges on ARM7TDMI.

Read the [structure analysis](docs/rom-structure.md) and
[pipeline](docs/patch-build-plan.md). The
[repair-edition instruction audit](docs/repair-edition-diff.md) and
[resource-control analysis](docs/repair-resource-analysis.md) explain the
32 MiB expansion and distinguish observed behavior from unknown author intent.

No ROMs, extracted resources, fonts, captures or built patches belong in Git or
source archives. The owner explicitly authorized dedicated test battery saves
under `tests/fixtures/soul-forge/`, with provenance and exact hashes. Other saves,
emulator states and RAM dumps remain outside the source project.
