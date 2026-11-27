# Soul forging: runtime research

Status: investigation only. No new forging patch has been implemented.

## Selected input and scope

The selected baseline is the fixed Simplified Chinese AU2J ROM, SHA-256
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
The original PGCG Simplified Chinese comparison is
`8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9`.

The supplied conversation describes another author's soul-slot modification.
That modified ROM and its save have not been supplied. The following results
describe the two identified inputs above and cannot establish compatibility
with the other author's modification.

## Naturally reached forge

The isolated mGBA command runner continued from the initial Warrior's natural
forest encounter, defeated the first slime, passed the arena introduction and
royal audience, and walked to the smith at the east end of the main shop row.
All navigation and inventory actions used ordinary button events. No inventory,
progression or shop state was changed through RAM writes in this section.

The actual forge panel has three material slots to the right of the inventory.
On opening it, the live manager pointer at `0x03006500` was `0x02032338` and its
mode at `+0` was 6. Its state at `+0x18`, cursor at `+4`, and flags at `+0x28`
were zero after dismissing the smith's opening dialogue. The three records at
`+0x104`, `+0x114` and `+0x124` were empty. The currency record begins at
`+0x134`. The initial character had 400 gold and an equipped starter sword.

Native weapon rejection was verified through the actual interface:

1. From the bag, move left to select the equipped sword and press A to hold it.
   The manager's cached held-item kind at `+0xF4` becomes 2.
2. Move right five separate times to reach bag cursor 4, state 0, still holding
   that sword.
3. Press right once more. State remains 0 and cursor remains 4; all three forge
   records remain empty. The sword cannot enter the native forge panel.
4. Press B. Held-item kind returns to zero and the equipped sword remains.

This confirms the native weapon admission restriction dynamically. It does
not demonstrate placing a soul, consuming one, or upgrading a weapon. The
initial inventory contains no soul or three suitable forge materials, and no
successful forge operation was attempted.

Private evidence is under
`/Users/bhe/projects/ffta_data/shining-soul-2-analysis-20261127/`:

- `forge-natural-research.json`: input, driver, core and 15 stage artifact hashes.
- `runtime/forge-research-forge-open.*`: actual forge UI, state and both RAMs.
- `runtime/forge-research-held-weapon.*`: selected sword held by the native UI.
- `runtime/forge-research-weapon-edge.*` and `weapon-blocked.*`: before/after the
  extra right press at the bag boundary.
- `runtime/forge-research-weapon-cancel.*`: normal cancellation.

Each stage retains the exact command stream and source-state path. ROMs, game
text, memory dumps and captures remain outside this source project.

## Existing repair regression: Up in the currency panel

The repair changes ROM offset `0x7FF84` from Thumb `movs r0, #0x40` to
`movs r0, #0x20`. A preceding branch at `0x0807FF60` already handles Left
(`0x20`) and exits the currency panel. Consequently, changing the second mask
to Left makes the native Up return path unreachable.

This was verified by a **synthetic UI control-state fixture**, separate from
the natural navigation above. Starting with the actual forge-open state, set
the existing manager state to 17, cursor to 0 and flags to 4. No ore items or
currency were fabricated; the native UI immediately clears the flags. The
same fixture was loaded on each exact ROM and ordinary Up/Left events were
then applied. No forge commit or battery save occurred.

| Input | Original PGCG result | Fixed version result |
| --- | --- | --- |
| Up (`0x40`) | State 16, cursor 1 | State 17, cursor 0 |
| Left (`0x20`) | State 0, cursor 24 | State 0, cursor 24 |

An instruction trace at `0x0807FF84` records the same `r1 = 0x40` for Up in
both runs. The divergent state readback directly confirms the broken control
path. This is an executed UI regression test, not natural acceptance of a
three-material forge transaction.

The complete fixture, RAM edits, exact commands, ROM/state/driver hashes,
before/after manager dumps, screenshots and register traces are in
`forge-up-regression-synthetic/report.json` and its adjacent files. No source
fix was made during this research.

## Remaining design questions

The requested enhancement needs a new admission path for a weapon in the first
slot and a soul in the third, separate validation and confirmation, and one
atomic native inventory transaction. The precise suffix-number semantics,
level extraction, overflow policy, cancellation behavior and compatibility
with the other author's soul-slot change require review before implementation.
No conclusion about those behaviors follows from the screenshots alone.
