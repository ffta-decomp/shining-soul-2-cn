# Requested gameplay features

Two independent baseline patches are maintained. Both authenticate the original
PGCG + suni007 Simplified Chinese repair ROM
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
Apply either directly to that input; the patches must not be stacked.

## GEAR: implemented and bounded emulator acceptance

Current GEAR05 ROM: `90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1`.
Its artwork fix reuses the full native ACC slot background and caption, with
aligned icon/cursor positions in inventory, shop, bank and forge. Opaque art
pixels match exactly; native equipment/stat/save/fresh-core checks, positive
forging and the cold HP route passed on this candidate. The historical GEAR03
evidence below retains its original identities; latest proof is in the
[accessory record](soul-accessory.md#accepted-artwork-fix-gear05).

ROM SHA-256:
`5812113d179fb1fd858ff30273a227249bf8fb2c64f4cb43eabb7b641f67200e`.
The feature profile combines the following owner-requested changes:

- Enemy overhead HP bars using native actor HP, coordinates and render queues.
- First-slot weapon plus third-slot soul forging, with the middle slot empty.
  Consume one soul and add its native level to weapon +N, refusing values above 20.
- Repurpose the original soul equipment position as a second accessory slot,
  retain the original accessory slot, and disable soul activation/HUD gauge.
  Preserve existing soul records so they can be removed into the bag.

The exact GEAR03 has a battery-free cold route to the first slime, damage/menu/
death replays, controlled forge transaction and refusal cases, native two-slot
accessory placement, and native property traces. Accessory before/after battery
saves were written through the native menu and loaded in separate fresh cores;
both records and additive effects persist.

The authorized soul-forging fixture pair proves +3→+5, soul consumption,
unchanged other weapon bytes, gold and forging accumulator after native save
and fresh-core cold load on earlier forge02 candidate
`52b0b90b3129f078010dc1a50b2db231247034a0445a64660d86aff609621a93`.
GEAR03 separately passed forged-result persistence using an explicit matching
battery input and its existing positive-result CPU/RAM fixture for the native
writer. Actual buttons return the weapon and save; a fresh process uses only
the resulting battery and ordinary Continue inputs. It retains +5, consumed
soul, other weapon bytes, 400 gold and accumulator 20000. The generated SAV is
`64a968a69ce363da71c4c2e1e771453d4c80c8f4dff4b90f986f933d8c71926d`.
Both candidate histories remain explicit in the fixture manifest; original
committed battery files are preserved.

See [HP trace](enemy-hp-trace.md), [emulator evidence](emulator-testing.md),
[forging plan/status](soul-forging-plan.md) and [accessory evidence](soul-accessory.md).
Other maps, bosses, every accessory, multiplayer and physical hardware remain
outside completed acceptance.

## Independent personal-warehouse browser: accepted two-role runtime fixture

Current avatar candidate 09 ROM SHA-256:
`f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4`.

The current owner-selected design retains each created character's personal
bank in the existing 64 KiB SAV. The bank UI browses owners and unlocked pages
with L/R, allowing native deposits and withdrawals. Uncreated or invalid
characters are unavailable. Current-character pointers and personal progress
are not swapped. A compact character-owned context and lazy dirty foreign
caches avoid a permanent eight-bank RAM copy and per-frame Flash reads.

This supersedes the experimental canonical shared-warehouse format; those
experiments are historical evidence, not the final storage architecture. The
browser is a separate baseline patch and includes no GEAR features.

Build/BPS replay, host tests and native bridge review pass for 09. The exact
candidate passed a state-free original-format battery boot, complete native
bank UI, A-to-B deposit and B-to-A withdrawal, ordinary save, and separate
fresh-core battery-only cold loads of both characters. An explicitly controlled
NPC callback/position fixture reached the bank; this is not natural town
navigation acceptance. Side-page numbers belong to the selected owner. The cropped half-face and
small number in the passage identify the selected character; the old footer
name toast was removed. Uncreated slots were
skipped. Unrelated foreign bytes and other sectors remained identical.
See [storage](warehouse-browser.md), [UI](warehouse-browser-ui-analysis.md) and
[authorized fixture](../tests/fixtures/warehouse-browser/manifest.json).

## Test-save authorization

The owner explicitly authorized generated test battery fixtures under
`tests/fixtures/soul-forge/`, `tests/fixtures/soul-accessory/` and
`tests/fixtures/warehouse-browser/`. Their manifests
pin controlled item creation, exact ROM/SAV hashes, native save commands and
fresh-process verification. No existing user's progress was copied. This
exception does not authorize committing arbitrary saves, emulator states,
ROMs or extracted resources. The owner separately requested curated final
README screenshots; only the five captures listed in
[their manifest](screenshots/manifest.json) are included. Other captures,
font atlases, states and RAM dumps stay external. Use fixture copies for tests.
