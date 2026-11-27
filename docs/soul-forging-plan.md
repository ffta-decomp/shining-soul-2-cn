# Soul forging: implementation review

Status: investigation and proposal only; no soul-forging patch is installed.
The accepted health-bar prototype remains unchanged.

## Requested behavior

Use a weapon in the first forge slot and a soul in the third slot. On a
successful confirmation, consume that soul and increase the weapon's numeric
`+N` suffix by the soul's level. Preserve the weapon's identity and all other
attributes. The separate soul-slot-to-accessory modification mentioned in the
reference screenshot has not been supplied.

The working baseline is the pinned Simplified Chinese repair edition, with
the already accepted health-bar feature retained in the future combined
profile. A different modified ROM needs separate hash/layout/hook validation.

## Proposed recipe boundary

- First slot: one weapon. Third slot: one soul. Second slot: empty.
- Ordinary three-material recipes follow the original path.
- The new soul recipe consumes only the soul, with no implicit gold payment.
  Ordinary ore forging retains its original payment UI and behavior.
- Read the soul's level through the native item definition, not the visible
  translated name or a guessed item-ID arithmetic rule.
- Propose a maximum suffix of 20: the actual JP valuation code directly indexes
  a 21-entry suffix table. Refuse a result above 20 without consuming anything;
  do not clamp or wrap. Review the other native stat consumers during implementation.
- Treat an absent numeric suffix as zero; a valid level-2 soul turns a weapon
  with no numeric suffix into `+2`.
- Keep the result in the first staged forge slot, with all other weapon bytes
  unchanged. Clear only the third soul slot. This transaction needs no free
  bag slot; later removal/closing uses the native ownership lifecycle.
- Preserve original cancellation/return behavior for items placed on the tray.

These are reviewable defaults. The screenshot does not specify second-slot
contents, treatment of weapons without an existing suffix, payment policy or
maximum suffix behavior. Owner review must finalize these rules before implementation.

## Verified native locations

| Binding | Actual JP evidence |
| --- | --- |
| Item record | 16 bytes; weapon kind 2, soul kind 7 |
| Numeric weapon suffix | Unsigned byte at item `+6`; native item-name formatter `0x080606CC`, load `0x08060796` |
| Separate attributes | Modifier at `+4` and grade at `+7` must remain unchanged |
| Soul definition | `0x083E664C + id * 0x188`; native packed kind/level word at definition `+0x17C` |
| Soul level | Low four bits of that definition word; actual JP reader `0x08010F7C..0x08010F84`, observed levels 1..5 |
| Valuation bound | `0x0805B4C0` indexes suffix table `0x084C002C`; 21 entries precede the next grade table at `0x084C0080` |
| Forge manager | `*(u32 *)0x03006500`; mode 6; three 16-byte staged inputs at manager `+0x104`, `+0x114`, `+0x124` |
| Admission/readiness | Held-item gate near `0x0807CBE2`; ready checks near `0x0807FC24` and `0x08080330..0x08080380` |
| Confirm/commit | State 18 at `0x08080090`; state 19 at `0x0808017C`; native generator call at `0x08080192` |

Natural emulator navigation reached the actual forge UI. It rejected the
equipped short sword at the bag edge, corroborating the native material-only
admission check. No soul upgrade or item consumption has been implemented.

See `soul-forging-item-analysis.md`, `soul-forging-flow-analysis.md` and
`soul-forging-runtime-analysis.md` for evidence and remaining uncertainties.

## Pseudocode

```text
classify_recipe(tray):
    if first is weapon and second is empty and third is soul:
        return SOUL_UPGRADE
    if any staged item is a weapon or soul:
        return INVALID_NEW_RECIPE
    return original_recipe_classification(tray)

preflight_soul_upgrade(tray):
    validate native weapon/soul IDs and item types
    read original suffix and native soul level
    validate suffix representation and new value against native safe bounds
    require 0 <= original suffix <= 20 and 1 <= soul level <= 5
    require original suffix + soul level <= 20
    return an immutable plan or the normal refusal result

confirm(tray):
    if classification == INVALID_NEW_RECIPE:
        keep tray items unchanged and decline confirmation
        return
    if classification != SOUL_UPGRADE:
        use original confirmation and commit path
        return
    plan = preflight_soul_upgrade(tray)
    if invalid or user cancels:
        keep all original items available for native return
        return
    complete native confirmation/animation lifecycle
    revalidate the exact tray item records
    result = copy all 16 bytes of the original weapon
    change only its verified numeric suffix field
    commit the modified copy into the first staged slot
    clear only the third soul slot through the native ownership helper
    refresh the native item name, stats and forge UI
```

## Expected modification locations

- `engine/soul_forge.c`: recipe validation and suffix mutation.
- `engine/soul_forge_bridge.s`: reviewed JP admission/confirmation/commit hooks.
- `engine/include/soul_forge_native.h`: verified item layout and native bindings.
- `config/profiles/pgcg-suni007-sc-healthbar-soul-forge.json`: explicit combined
  build profile from the original pinned repair ROM, not a blindly stacked patch.
- Restore the original forge Up-key mask at `0x7FF84` (`20 20` to `40 20`)
  only in the new reviewed feature profile, keeping the accepted health-bar
  prototype and feature-off baseline unchanged.
- New fixture/replay checks for item records, visible suffix, payment and
  cancellation, using the existing isolated emulator driver.

Final hook addresses and field bounds belong in the accompanying native
analysis documents; unverified EU reference addresses must never be installed.

## Required verification

Use an explicitly labeled controlled fixture for the rare soul/weapon inputs,
separate from the naturally reached forge UI. Verify `+3` plus a level-2 soul
becomes `+5` if those values are valid in the native representation. Compare
all other weapon bytes before and after, confirm exactly one soul is removed,
and inspect the actual item-name/stat display. Check cancellation, invalid
types, wrong slot placement, absent suffix, limit refusal, insufficient
currency for ordinary ore forging and full-bag/close paths. Confirm ordinary
ore forging, RNG use and its saved forging accumulator are unchanged.

## Existing repair input regression

The repair edition changed ROM `0x7FF84` from `movs r0, #0x40` (Up mask)
to `movs r0, #0x20` (Left mask). A preceding Left branch already exits this
path. An explicit minimal synthetic control-state fixture, derived from the
naturally reached forge, reproduced the difference: Up returns original PGCG
state 17 to material state 16/cursor 1; the repair edition remains in state
17/cursor 0. Left behaves the same in both inputs.

This is runtime evidence for that control transition, not a naturally completed
three-ore forge. No fix has been installed. Private commands, traces and hashes
are in `forge-up-regression-synthetic/report.json` under the external analysis
directory. The proposed input repair is separate from the requested new recipe.

Native save followed by a new-core cold load must retain the resulting weapon
and soul consumption. Emulator state reload alone is insufficient. Recheck
the accepted health-bar route on the exact combined candidate hash.
