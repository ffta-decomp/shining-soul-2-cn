# Soul forging: accepted implementation and evidence

Current profile: GEAR05, with unchanged recipe semantics and the accessory
artwork fix. Current ROM SHA-256:
`90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1`.

The source-level transaction and effect contract is in the
[implementation handoff](implementation-handoff.md). The native forging
positive case was repeated on GEAR05. Historical GEAR03 ROM SHA-256:
`5812113d179fb1fd858ff30273a227249bf8fb2c64f4cb43eabb7b641f67200e`.
The profile builds directly from the original pinned repair input, not another
patched ROM. The independent warehouse browser is a different baseline patch;
do not stack it with GEAR.

The native forge transaction and refusal cases have been replayed on GEAR03.
Its accessory feature separately passed native save and fresh-core battery
reload. The committed soul-forging before/after battery fixtures establish
forged-result persistence on earlier forge02 ROM
`52b0b90b3129f078010dc1a50b2db231247034a0445a64660d86aff609621a93`;
GEAR03 now has a separate native-save/fresh-core verification recorded in the
same manifest. Original forge02 fixture files remain unchanged.
See the [authorized fixture manifest](../tests/fixtures/soul-forge/manifest.json).

## Requested behavior

Use a weapon in the first forge slot and a soul in the third slot. On a
successful confirmation, consume that soul and increase the weapon's numeric
`+N` suffix by the soul's level. Preserve the weapon's identity and all other
attributes. GEAR03 also implements the screenshot's soul-slot-to-accessory request; see [its native analysis and evidence](soul-accessory.md).

The working baseline is the pinned Simplified Chinese repair edition, with
the health-bar feature retained in the combined GEAR profile. A different modified ROM needs separate hash/layout/hook validation.

## Accepted recipe boundary

- First slot: one weapon. Third slot: one soul. Second slot: empty.
- Ordinary three-material recipes follow the original path.
- The new soul recipe consumes only the soul, with no implicit gold payment.
  Ordinary ore forging retains its original payment UI and behavior.
- Read the soul's level through the native item definition, not the visible
  translated name or a guessed item-ID arithmetic rule.
- The maximum suffix is 20: the actual JP valuation code directly indexes
  a 21-entry suffix table. Refuse a result above 20 without consuming anything;
  do not clamp or wrap. The cap is conservative native-table protection; it is not an audit of every stat consumer.
- Treat an absent numeric suffix as zero; a valid level-2 soul turns a weapon
  with no numeric suffix into `+2`.
- Keep the result in the first staged forge slot, with all other weapon bytes
  unchanged. Clear only the third soul slot. This transaction needs no free
  bag slot; later removal/closing uses the native ownership lifecycle.
- Preserve original cancellation/return behavior for items placed on the tray.

The owner reviewed and authorized these rules before implementation. Weapon
IDs must be below 747, soul IDs below 40, and the weapon status byte must be
zero. Malformed layouts, IDs, levels or suffixes are refused without mutation.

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

Natural emulator navigation reached the actual forge UI and established its
original material-only admission behavior. The installed C service adds the
ordered weapon/soul recipe while preserving the native confirmation animation
and generic ownership helpers.

See `soul-forging-item-analysis.md`, `soul-forging-flow-analysis.md` and
`soul-forging-runtime-analysis.md` for evidence and remaining uncertainties.

## Accepted control-flow summary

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
    revalidate the current ordered tray and native item bounds
    result = copy all 16 bytes of the original weapon
    change only its verified numeric suffix field
    commit the modified copy into the first staged slot
    clear only the third soul slot through the native ownership helper
    refresh the native item name, stats and forge UI
```

## Implemented modification locations

- `engine/soul_forge.c`: recipe validation and suffix mutation.
- `engine/soul_forge_bridge.s`: reviewed JP admission/confirmation/commit hooks.
- `engine/include/soul_forge_native.h`: verified item layout and native bindings.
- `config/profiles/pgcg-suni007-sc-enhancements.json`: explicit combined
  GEAR build profile from the original pinned repair ROM, not a blindly stacked patch.
- Restore the original forge Up-key mask at `0x7FF84` (`20 20` to `40 20`)
  only in the reviewed feature profiles, keeping the separate health-bar
  prototype and feature-off baseline unchanged.
- New fixture/replay checks for item records, visible suffix, payment and
  cancellation, using the existing isolated emulator driver.

Exact hook addresses and field bounds belong in the accompanying native
analysis documents; unverified EU reference addresses must never be installed.

## Verification results and remaining work

Rare weapon/soul inputs are explicitly controlled synthetic fixtures derived
from a separately preserved naturally reached forge scene. Actual buttons drive
admission, placement, Yes/No and animation. On GEAR03 they reproduce +3 plus a
level-2 soul becoming +5, plain +0 becoming +2, B/No cancellation, +20 overflow
refusal, invalid soul ID 40, occupied middle slot, wrong kind and nonzero weapon
status. Only the enhancement byte changes on success and one soul kind clears.
The ordinary ore/RNG control and forging accumulator comparisons belong to the
earlier forge02 evidence; do not silently relabel them as GEAR03 results.

The forge02 fixture writer used the native save-and-quit menu. Independent new
cores then loaded only ROM and battery copies with ordinary title/continue
buttons, without save-state loading or RAM edits. They retained +5, consumed
soul, 400 gold and accumulator 20000. The fixture manifest pins both 64 KiB SAV
hashes, exact 16-byte records, controlled edits and emulator identities. The
owner explicitly authorized committing these generated test saves; preserve
originals and use copies. No existing user save was copied.

GEAR03 has a separate cold-start health-bar route and accessory native-save/
cold-effect proof. GEAR03 also passed its own forged-result native-save/cold check: explicit
before-battery input plus its captured positive-result CPU/RAM fixture, native
buttons to recover bag5 and save, then a new process with only the generated
battery and ordinary title/continue inputs. Cold state contains weapon
`02000000000005000000000002004500`, soul kind zero, 400 gold and accumulator
20000. All 15 non-enhancement weapon bytes match the before record. The new
65,536-byte SAV SHA-256 is
`64a968a69ce363da71c4c2e1e771453d4c80c8f4dff4b90f986f933d8c71926d`.
The native primary/associated checksums pass and the original input battery is
unchanged. The writer reuses a controlled CPU/RAM fixture; the cold process
loads no state and performs no RAM edits. Remaining acceptance includes broader
full-bag/close, map, item and multiplayer coverage.
Emulator persistence does not establish physical cartridge acceptance.

## Existing repair input regression

The repair edition changed ROM `0x7FF84` from `movs r0, #0x40` (Up mask)
to `movs r0, #0x20` (Left mask). A preceding Left branch already exits this
path. An explicit minimal synthetic control-state fixture, derived from the
naturally reached forge, reproduced the difference: Up returns original PGCG
state 17 to material state 16/cursor 1; the repair edition remains in state
17/cursor 0. Left behaves the same in both inputs.

This is runtime evidence for that control transition, not a naturally completed
three-ore forge. The reviewed GEAR profile restores the original Up mask. Private commands, traces and hashes
are in `forge-up-regression-synthetic/report.json` under the external analysis
directory. This input repair is separate from the deterministic recipe logic.

The earlier native-save/cold result and exact-GEAR03 runtime replay remain
separate evidence categories. Emulator state reload alone is insufficient for
battery persistence; exact candidate hashes must accompany every acceptance claim.
