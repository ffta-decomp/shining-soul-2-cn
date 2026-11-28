# Shining Soul II: Simplified Chinese patches

Source repository: [ffta-decomp/shining-soul-2-cn](https://github.com/ffta-decomp/shining-soul-2-cn). Neither the current tree nor Git history includes a ROM, generated patch or extracted game resource.

Two independent feature patches target the original **PGCG + suni007 Simplified
Chinese repair edition**. **Build either directly from that input; do not stack
them.** The warehouse browser preserves each character's own bank.

## GEAR05: HP bars, soul forging and two accessories

- Enemy overhead bars follow native HP.
- Forge with a weapon in slot 1, an empty slot 2 and a soul in slot 3. Confirming consumes the soul and adds its level to weapon +N, up to 20. Overflow and cancellation consume nothing; the recipe charges no additional gold.
- The former soul equipment position becomes a second accessory slot. Both accessories contribute effects; soul activation and its HUD gauge are disabled. An existing equipped soul can be returned to the bag for forging.
- Both accessory positions reuse the native accessory background and ACC caption. Item icons, pickup hands and cursor anchors align consistently across inventory, shop, bank and forge screens.

GEAR05 repeated the cold HP route, positive soul forging, native artwork and
equipment/effects, and native-save/fresh-process battery-load checks. Refusal
and cancellation have prior emulator evidence and current actual-C tests.
Rare forge inputs are explicitly controlled test items. Other weapon bytes,
gold and the forging accumulator remain unchanged. See [forging](docs/soul-forging-plan.md),
[accessories](docs/soul-accessory.md) and [HP evidence](docs/emulator-testing.md).

![Matching empty accessory slots](docs/screenshots/gear-accessory-empty.png)

![Two equipped accessories and alignment](docs/screenshots/gear-accessory-equipped.png)

[Implementation handoff](docs/implementation-handoff.md): native accessory calculation, previews, forge transactions and evidence boundaries.

## Independent warehouse browser

In the bank, use **L / R** to browse created characters and their unlocked pages.
Use native **A** pickup/placement and **B** cancel/exit controls.

- The small face and number **1–8** in the gap identify the bank owner. The original right-hand numbers **1–5** always identify that owner's pages.
- A bag-held item may cross owners for deposit. Put down or cancel a bank-held item before crossing owners; L/R then cycles only its source owner's pages.
- Missing/invalid characters are unavailable. Page purchases are allowed for the active character only, never a foreign owner.
- The native 64 KiB battery layout and personal progress remain intact. Foreign writes change only bank/checksum fields; changes remain in RAM until ordinary saving. There are no per-frame Flash reads.

**Avatar build 09 passed exact-candidate emulator acceptance:** original-format
two-character cold loading, avatar/owner switching, 1–5 pages, held-item rules,
cross-owner transfers, ordinary saving and independent battery-only cold loads
of both roles. Unrelated foreign character data remains unchanged. Two
independent builds produced byte-identical ROM, payload and BPS outputs. Tests use a controlled NPC
callback to enter the full native bank UI; subsequent transfers and saves use
actual buttons. They do not establish a natural walking-route acceptance.
[Storage/compatibility](docs/warehouse-browser.md) · [UI/controls](docs/warehouse-browser-ui-analysis.md)
· [Avatar resources](docs/warehouse-avatar.md)

Actual gameplay captures from the accepted avatar build:

![Character 1 warehouse](docs/screenshots/warehouse-owner-1.png)

![Character 2 warehouse](docs/screenshots/warehouse-owner-2.png)

![Five-page warehouse layout](docs/screenshots/warehouse-five-pages.png)

All published captures must belong to the same accepted ROM. See the
[capture provenance](docs/screenshots/README.md).

## Build and versions

Requirements: Python 3, ARM-capable Clang and `arm-none-eabi-` GNU binutils.
Keep ROMs and outputs outside the project. Output directories must not exist.

```sh
python3 tools/build.py --mode patch --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-enhancements.json \
  --output-dir /path/to/new-gear-build

python3 tools/build.py --mode patch --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-warehouse-browser.json \
  --output-dir /path/to/new-browser-build

python3 -B -m unittest discover -s tests -v
```

The builder checks the input hash, original hook bytes, write bounds and BPS
replay. Baseline mode is byte-identical. Recorded SHA-256 identities:

| Version | SHA-256 |
| --- | --- |
| Original repair input, 32 MiB / AU2J | `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` |
| GEAR05 | `90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1` |
| Warehouse avatar 09 | `f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4` |

The 53 host tests cover construction, resource bounds, item and bank policies.
Avatar preparation additionally checks all 9 classes × 16 colors against the
actual ROM: 144 combinations. These checks do not establish rendered gameplay,
battery persistence or hardware acceptance. Other maps, bosses, every equipment
combination, multiplayer and physical cartridges are not fully validated.

## Research and resource boundaries

[ROM structure](docs/rom-structure.md) · [Repair differences](docs/repair-edition-diff.md)
· [Resource control flow](docs/repair-resource-analysis.md) · [Build pipeline](docs/patch-build-plan.md)
· [Feature/evidence status](docs/feature-requests.md)

No ROMs, extracted text/fonts/tiles, font atlases, emulator states, RAM dumps,
arbitrary captures or built patches belong in Git or source archives. The
owner explicitly authorized two narrow exceptions:

- Generated test batteries only under `tests/fixtures/soul-forge/`, `soul-accessory/` and `warehouse-browser/`, with manifests. They contain no existing user progress; test copies and preserve originals.
- The five selected real README screenshots listed under `docs/screenshots/`, with provenance. This does not authorize other captured game content or resource assets.

The original PGCG translation retains separate comparison profiles. Historical
candidates, original test batteries and their evidence remain distinct.
Emulator save/cold-load success does not establish cartridge or multiplayer support.
