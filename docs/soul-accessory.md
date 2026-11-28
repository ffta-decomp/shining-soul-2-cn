# Repurposed soul equipment slot

For the end-to-end storage/calculation/preview contract, read the
[implementation handoff](implementation-handoff.md).

The combined enhancement profile uses the original soul equipment record as a
second accessory slot. The original accessory slot remains available. Bag souls
remain kind 7 and feed the deterministic forging recipe.

## Native representation and hooks

These bindings apply only to the pinned Simplified Chinese fixed ROM. The EU
source guide at `MatyMeatBoy/SS2Decomp`, commit
`42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b`, is NONMATCHING; addresses and
record offsets below were checked against the actual JP-derived input.

| Binding | Actual address or offset | Behavior |
| --- | --- | --- |
| Current character | pointer at `03003580` | Character storage in EWRAM |
| Repurposed record | character `+138`, 16 bytes | Original soul record |
| Original accessory | character `+148`, 16 bytes | Unchanged native accessory |
| Accessory definitions | `083A3084`, stride `18C`, count 96 | Kind 6, IDs 0–95 |
| Accessory properties | definition `+178` | Existing native effects |
| Property application | `0801AE64` | Native effects, before later stat clamps |
| Stat insertion | `0801BB00` | Apply both accessory definitions |
| Soul template skip | `0801B81A` → `0801B85E` | Set original soul-template local to zero |
| Soul activation | replacement at `0805D844` | Clear derived activation and local charge |
| Unsafe soul HUD block | `08013F64` → `0801419C` | Skip soul ID lookup, charge and summon rendering |

The slot keeps native kind/id/modifier/enhancement/grade bytes and native item
ownership operations. No save field or save length is added. An existing kind-7
record stays in the slot and can be picked up and returned to the bag. Its two
derived activation bytes at item `+9/+A` are cleared; identity and all other
payload bytes are preserved. Runtime local-player charge at player `+CE` is
cleared independently.

Clearing activation alone would be insufficient: the original HUD reads a soul
resource before testing activation, so an accessory ID above 39 would index the
wrong definition table. Both the original stat soul-template read and the HUD
soul block are skipped before that lookup.

## Input and statistics

The existing menu's state 5 owns the new slot; state 6 still owns the original
accessory slot. A valid kind-6 held item may enter state 5 from the bag's left
edge or move upward from state 6. State 5 permits native A pickup/placement and
swap handling for accessories; other held kinds cannot be placed there. An
empty hand may pick up a legacy soul. The C service does not move item ownership.

Both accessories use the native effect function. When previewing a kind-6 item
in state 5, the first accessory is restored from the original record and only
the second accessory uses the preview. Previewing state 6 keeps the native first
accessory preview and the equipped second accessory. Native downstream stat
caps and derived-stat calculations still execute once afterward.

Input services consume only the working repeat buffers. The original debounce
source at `030013C0` is not modified. Soul forging's bag-to-tray admission also
uses a scoped runtime flag until physical Right release, preventing a held key
from advancing immediately into the second tray cell.

## Validation and limitations

`tests/test_soul_accessory.py` compiles and executes the actual C with isolated
native bindings. It checks dual property application, each slot's preview,
invalid accessory IDs, old-soul record preservation, local-player-only charge
clearing, and valid/invalid UI placement policy.

Native emulator acceptance is now recorded for exact GEAR03 ROM
`5812113d179fb1fd858ff30273a227249bf8fb2c64f4cb43eabb7b641f67200e`:

- Actual inventory buttons equip ring 41 from bag 7 into the former soul slot
  and ring 40 from bag 8 into the original ring slot. Native ownership clears
  the bag kinds and retains both equipment records.
- Independent none/original-only/new-only/both native traces at
  `0801BB00..0801BB12` show ring 40 contributes modifier `+0` by 5 and base
  `+14` by 40; ring 41 contributes modifier `+0` by 8 and base `+2` by 8.
  Together they contribute 13, 40 and 8 respectively. These are raw native
  effect offsets, not invented display-stat labels.
- The original ring's native active byte 9 is 1. The new slot's derived bytes
  9/A are zero and its independently validated accessory definition still
  contributes through the new policy.
- Native before/after save-and-quit writes produce 65,536-byte battery saves.
  Separate fresh emulator processes load only each ROM/battery pair and use
  ordinary title/continue buttons, with no state input or RAM edits. Both
  equipment records and the additive native effects survive cold load.

The owner explicitly authorized these generated test battery fixtures in
[`tests/fixtures/soul-accessory/`](../tests/fixtures/soul-accessory/README.md).
The [manifest](../tests/fixtures/soul-accessory/manifest.json) pins controlled
rare-item creation, native command hashes, core/probe identities and SAV hashes:

| Fixture | SHA-256 |
| --- | --- |
| Before | `32bac66aae8c8e464068e72d37bb10ce0b076b9641ddb057280a585c8e899ad9` |
| After | `54cbdfa50a103c1bd0e009fa9cba8a5f2fba7d4b37aef6cc8d8ea634264a53f3` |

No existing user save was copied. Preserve these originals and test private
copies. This acceptance covers the tested rings and native routes; all other
accessories, every item/preview combination, multiplayer and physical hardware
remain outside completed acceptance.

## Native equipment artwork

The background icon and ACC caption are bitmap tiles in the native BG2 map,
not ordinary text. GEAR03 attempted to copy three caption cells with a six-byte
request, but the actual `080013CC..080013DA` queue flush selects CpuSet32 and
uses `bytes >> 2`. It transferred only four bytes: actual VRAM became
`0000/004F/0055`, leaving the old SOUL caption's final cell and the complete old
Soul background. The host test's former plain `memcpy(6)` hid that truncation.

The corrected implementation reuses the full original ACC rectangle. Each row
has three visible cells plus a verified zero padding cell, so every request is
four-byte-aligned and exactly eight bytes:

| Native source | New-slot destination | Expected source cells |
| --- | --- | --- |
| `0600D2C0` | `0600D1C0` | `0000/018A/018B/0000` |
| `0600D300` | `0600D200` | `0000/01AA/01AB/0000` |
| `0600D340` | `0600D240` | `0000/004F/0050/0000` |

All source/destination signatures are authenticated before any queue entry is
submitted. Targets may contain the original Soul row, an already matching ACC
row, or the known word-truncated caption. Three changed rows require queue
count at most 397. The exact BG2 control `9A01` and menu identity/layout remain
guarded. Native inventory, shop, bank and forge modes 2/3/4/6 share this layout;
mode 5 does not draw this equipment panel and is excluded.

`SoulAccessoryMatchSlotArt` runs at the frame-tail hook after the complete
native sprite walk. It also scans pending native copies for destination-row
overwrites. If VRAM already looks correct but a full native map reload is
queued, it appends the affected rows again, avoiding a one-frame reversion at
VBlank. No transient source buffer, allocation, extracted graphic, font or
palette is added. The sources are the original persistent ACC VRAM rows.

The native ACC background begins at x8, while the old Soul box began at x4.
The second-slot item-icon center is therefore aligned from x12 to x16 at
`08081546` and `08081570`; its cursor anchor follows at `080806BE`.
All three change only `movs r0,#12` to `movs r0,#16`. Vertical positions and
native item ownership, stat properties and save layout stay unchanged.

`tests/test_soul_accessory_art.py` exercises actual C with deferred native-copy
semantics, including CpuSet32 truncation, full-map reload ordering, static-map
idempotence, partial-caption repair, capacity limits and source/destination
signature refusal. Screenshot/pixel validation is tied to the exact candidate
separately; the original GEAR03 battery fixtures retain their own provenance.

The HUD hook removes the dynamic soul lookup and activation block. Its static
SOUL caption/gauge is cleared from the native two-row shadow at `03005800`,
cells 16–21, after native tasks and before display upload. The helper requires
BG0 control `1C08` and exact cells `F011` through `F016`; it changes no HP/SP
or blink cells. Actual charblock tile zero at VRAM `06008000` was confirmed
transparent in the candidate field capture. Other scenes fail the guards. No copied
font or game asset is embedded in the source tree. Physical hardware behavior
has not been established.

## Accepted artwork fix: GEAR05

ROM SHA-256: `90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1`.
The empty-slot art was verified on inventory initial entry/reopen and full
native shop/bank/forge menus. The 252 opaque background pixels and 110 opaque
caption pixels match the original ACC slot exactly in each case; the 214
transparent pixels of the 24x24 comparison rectangle expose different world
positions and are not artwork mismatches. All three eight-byte map rows match.
Equipped item icons share x8; pickup hands and held-icon anchors also match the
original slot, with only their intended 32-pixel vertical separation.

Two real rings were equipped through native input from the authorized before
battery, then saved by the normal menu. A fresh core loaded only the exact
GEAR05 ROM and resulting battery and verified both records and native effects.
Result battery SHA-256:
`d1d05ad86b92dbf2636567be333fed403c75e1a148b6b7b7a464e2b161e88a3e`.
The original committed GEAR03 fixture files are unchanged; their manifest adds
the independent GEAR05 verification. Soul forging's +3/L2-to-+5 positive case
and the no-save 12,529-frame HP route also passed this candidate. A second
build reproduced ROM, payload and BPS bytes; HP-only feature-off rebuilding
retains original prototype hash `0ab13ade156f964f998d0c631950a0996fa85e94f0e22016451c6afb1fbfe826`.

[Final screenshots](screenshots/README.md) are curated owner-authorized README
illustrations. Original game graphics/font resources and diagnostic captures
stay external. Physical cartridge and multiplayer acceptance are not claimed.

An additional 91-frame native close/reopen capture found no visible legacy
art: the temporary original map appeared only during entirely black loading
frames; the first visible reloaded frame already matched ACC. This distinguishes
VRAM preload contents from what the player actually sees.
