# GEAR implementation handoff

This is the source-level entry point for the second accessory and soul-forging
features. The current profile is
[`pgcg-suni007-sc-enhancements.json`](../config/profiles/pgcg-suni007-sc-enhancements.json),
GEAR05 ROM SHA-256
`90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1`.
Input is the pinned repaired SC AU2J ROM; every address below is JP-derived,
not an EU address. The separate warehouse profile is independent.

## Files and shared native record

| Responsibility | Source |
| --- | --- |
| Second-slot admission, activation suppression, property calculation and artwork | [soul_accessory.c](../engine/soul_accessory.c) |
| Native stat/activation Thumb bridges | [soul_accessory.s](../engine/soul_accessory.s) |
| Forge preflight and transaction state machine | [soul_forge.c](../engine/soul_forge.c) |
| Shared inventory-input wrapper and native removal import | [soul_forge_bridge.s](../engine/soul_forge_bridge.s) |
| Record definition and constants | [soul_forge_native.h](../engine/include/soul_forge_native.h) |

Each native item occupies 16 bytes. Kind/id/modifier are u16 at `+0/+2/+4`;
`+6` is the u8 numeric enhancement, `+7` grade, `+8` status and `+9` active.
The remaining bytes remain native payload. These features add no item/save
field, no new Flash layout and no persistent heap allocation.

## Second accessory: storage and calculation

The character pointer is at `03003580`. Original Soul record `character+138`
is repurposed; original accessory `+148` stays in place. New placement requires
kind 6 and ID below 96. Existing kind-7 equipped souls retain identity and can
be picked up into the bag; new Soul placement is refused. The input service
keeps native pickup/place/swap ownership and modifies only working input
buffers, never the physical debounce source.

Original Soul-template stat lookup is skipped at `0801B81A`. The native ring
stage at `0801BB00` enters `SoulAccessoryStatsBridge`, passing the original ring
definition, base-stat buffer, modifier buffer and optional preview item.
Definitions are at `083A3084 + id*18C`; their native property data begins at
`+178`. The C service applies each valid definition exactly once using native
`0801AE64`, sharing the same buffers:

```text
existing base stats and other native equipment contributions
apply(original accessory definition, stats, modifiers)
apply(second accessory definition, stats, modifiers)
continue native downstream caps and derived-stat calculation once
```

Additive fields consequently accumulate. This patch introduces no separate
percentage multiplier or final-panel adjustment. Special effects, percentages,
flags, widths and combination behavior remain whatever the native routine
implements; two calls alone do not prove every special-effect pair stacks.
Ordering is original accessory, then second accessory. Full special-effect
combination coverage remains outstanding.

For a kind-6 preview in new-slot state 5, restore the actual original ring as
first and substitute the preview only as second. For original-slot state 6,
keep the native first-slot preview and actual second accessory. This avoids
applying a preview twice or losing the other equipped item's contribution.

The replacement activation function clears only derived item bytes `+9/+A`
and local-player charge. Old Soul identities are retained. The old Soul HUD
lookup is skipped before dereferencing its definition, because ring IDs can
exceed the 40-entry Soul table. Merely hiding a gauge would leave that unsafe
read. Artwork is handled separately: see the exact three aligned BG2 copy rows,
pending-map reload handling and x12-to-x16 anchors in
[the accessory artwork record](soul-accessory.md#native-equipment-artwork).

## Soul forging: recipe and value

This adds a deterministic recipe to native forge mode 6:

```text
slot 1 = weapon kind 2, valid ID <747, status byte zero
slot 2 = empty
slot 3 = soul kind 7, valid ID <40
held item and staged currency = empty
new enhancement = original enhancement + soul definition level
```

Soul level comes from
`*(u32 *)(083E664C + soul_id*188 +17C) & 15`, not the item's `+6`, translated
name or ID arithmetic. The packed metadata must also satisfy `metadata>>4<=7`;
level must be 1..5. An absent numeric suffix is zero. Both original and result
must be at most 20. The cap protects native indexing into the 21-entry table
at `084C002C` before `084C0080`; it is not a complete audit of every stat
consumer. Overflow is rejected rather than clamped or wrapped.

A +3 weapon with a level-2 Soul becomes +5. Only enhancement byte `+6` changes;
weapon kind, ID, modifier, grade, status and the other 15 bytes are preserved.
Soul properties/skills are not copied onto the weapon. Native weapon code
interprets the new +N normally; +N is not a separately invented direct damage
bonus. No gold fee, forge-accumulator update, random roll or success chance is
added. Ordinary three-material forging retains its original generator/payment.

## Soul forging: admission, confirmation and commit

The wrapper at `0807CA00` surrounds the complete original input handler, with
its displaced prologue replayed and the C stack boundary aligned. Manager is
`*(u32 *)03006500`; tray records begin at `+104/+114/+124`, held record at
`+F4`, currency at `+134`, state at `+18`, flags at `+28`.

| State/flag | Meaning |
| --- | --- |
| 16 | Native staged forge inputs |
| 18 | Native Yes/No confirmation |
| 19 | Native animation |
| `20000000` | Admission latch until physical Right release |
| `40000000` | Custom recipe pending |

Weapons are admitted only into slot 1 and souls only into slot 3. Middle-slot
or invalid custom-item actions are refused. The Right latch prevents one held
press from entering slot 1 and immediately advancing to slot 2. Down on a valid
recipe enters the original confirmation UI; No/B returns unchanged.

```text
on each pending confirmation/animation input pass:
    validate the current tray, held item, currency and native metadata again
    if invalid: clear pending state and return all staged items to native control
    if confirmation No/B: return to tray without consuming anything
    if native animation is not done: wait normally
    otherwise:
        write only first tray item's enhancement byte
        native_remove(location=16, index=2)
        clear pending/readiness flags, reset animation state, return to tray
```

`SoulForgeEvaluate` prepares a temporary 16-byte result, not a persistent
snapshot across the animation. Commit revalidates the live recipe. The weapon
stays in tray slot 1, so no free bag slot or fallible inventory insertion is
needed. No allocation, RNG call or scheduler yield occurs between mutation and
Soul removal. This is an in-RAM commit, not a power-loss-atomic Flash operation.
Native removal marks the third slot empty by clearing kind; old non-kind bytes
can remain without representing an owned Soul. Native pickup/close later
returns the staged weapon through its normal lifecycle. Ordinary save persists
the resulting records.

The profile also restores the original Up navigation mask at `0007FF84`,
separately from the custom recipe. Preserve it when comparing the repaired ROM's
forge navigation; see [the detailed forge record](soul-forging-plan.md).

## Acceptance and handoff rules

- Actual-C tests cover record preservation, both-slot previews, invalid IDs,
  suffix bounds, cancellation, stale recipe handling and native ownership calls.
- GEAR05 native UI equipped rings 41 and 40, saved, and fresh-core battery-only
  reload retained both records and effect deltas: modifier offset 0 +13, base
  offset 2 +8 and base offset 14(hex) +40. These are native buffer offsets,
  not guessed player-facing stat names.
- GEAR05 native forging executed +3/level2 to +5; the other weapon bytes,
  gold 400 and forge accumulator 20000 remained unchanged, and the Soul emptied.
- Forged-result native-save/fresh-core persistence has separate GEAR03 evidence;
  original committed forge02 battery fixtures keep their own hashes. Do not
  relabel those older files as GEAR05 output.
- Exact GEAR05 HP regression, accessory artwork, ordinary save/cold load and
  repeat ROM/payload/BPS builds passed. Host tests, native emulator results and
  physical hardware/multiplayer acceptance remain separate.

Fixtures and provenance: [accessories](../tests/fixtures/soul-accessory/manifest.json),
[forging](../tests/fixtures/soul-forge/manifest.json). Detailed native research:
[accessories](soul-accessory.md), [forge design](soul-forging-plan.md),
[item layout](soul-forging-item-analysis.md), [forge flow](soul-forging-flow-analysis.md).
Keep private ROM/SAV originals and diagnostic files external; run tests on copies.
Use typed Thumb BX imports, pin full input hashes and expected hook bytes, and
never install code or fixes into vendor dependencies.
