# Soul forging: native flow and ownership investigation

This is a read-only investigation for review, not an implemented feature. No
health-bar source, profile, ROM or save was changed. The main proposal is
[soul-forging-plan.md](soul-forging-plan.md).

## Inputs and evidence boundary

JP fixed simplified-Chinese ROM SHA-256:
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
The original simplified PGCG ROM is retained for comparison:
`8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9`.

The source guide is [SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp),
revision `42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b`,
`src/code_0807A5D4.c`. Its EU interaction handler is explicitly a NONMATCHING
draft, so it supplies navigation clues rather than proof of JP equivalence.
The addresses below were checked in the actual JP binary. Private source
copies, byte evidence and disassembly stay in the external
`soul-forging-research/` artifact directory.

## Verified JP bindings

| Purpose | JP address or field | Observed evidence |
| --- | --- | --- |
| Shared inventory interaction handler | `0x0807CA00` | State dispatch table at ROM `0x7CAB8`, state word `+0x18` |
| Menu manager pointer | `*(u32 *)0x03006500` | Literal loads throughout interaction and commit paths |
| Mode / cursor / state / flags | Manager `+0x00 / +0x04 / +0x18 / +0x28` | Actual loads and state stores |
| Held item / source / source index | Manager `+0xF4 / +0x1C / +0x20` | Selection copies and removal calls |
| Three staged records | Manager `+0x104 / +0x114 / +0x124` | 16-byte addressing in slot handling and commit |
| Reserved currency record | Manager `+0x134` | Copy from held item before state 18 |
| Slot selection state 16 | `0x0807FAD0` | Entry in state dispatch table |
| Currency selection state 17 | `0x0807FF5C` | Entry in state dispatch table |
| Confirmation state 18 | `0x08080090` | Entry in state dispatch table |
| Animation-complete commit state 19 | `0x0808017C` | Tests manager `+0x0C` before mutation |
| Remove inventory location | `0x0807C4DC` | Location 16 clears only the staged record's kind halfword |
| Place inventory location | `0x0807C604` | Copies all 16 item bytes into the selected location |
| Three-input classifier | `0x080843C0` | All three kind halfwords must equal 9; ordered subtype patterns |
| Random item synthesis | `0x080845DC` | Three-record permutation, RNG, recipe/fallback paths |
| Add result/refund to bag | `0x0805B11C` | Calls from commit, cancel and outer-menu cleanup |
| Find free bag location | `0x0805D654` | Called immediately before commit result insertion |

The forge's actual manager mode is **6**. A natural new-game route reached its
UI without RAM edits. In that capture the manager was `0x02032338`, with
mode 6, cursor/state zero and empty staged slots.

## Admission has several separate gates

1. In mode 6, moving a held item right from the bag edge reaches
   `0x0807CBE2..0x0807CC10`. Kind 10 is currency: it can enter state 17 only
   when flag `0x04` is set. Other held records must have kind 9 to enter the
   three-slot panel. This excludes a native kind-2 weapon.
2. The slot-placement path counts nonempty records at `+0x104`, `+0x114`,
   `+0x124`; `0x0807FC24` compares that count with three.
3. The common interaction tail repeats this count **every frame** at
   `0x08080330..0x08080380`, setting or clearing flag `0x04`. Changing only
   the placement-time flag would be undone on the next frame.

The emulator investigation also confirmed the weapon gate naturally: the
equipped short sword was selected, moved to bag cursor 4, and another Right
input left the UI at state 0/cursor 4 with all three staged slots empty. The
held record was kind 2; the original equipped weapon remained owned. Captures
are `runtime/forge-research-held-weapon.*`, `weapon-edge.*` and
`weapon-blocked.*`, with their input scripts.

Therefore replacing only the random result generator cannot implement
weapon-in-slot-1 plus soul-in-slot-3. Admission, readiness and confirmation
must recognize that ordered pair separately from native three-material forge
recipes.

## Reservation, charge, confirmation and commit

Selecting or dragging an item creates a held copy; the original is not removed
merely by holding it. Placing it in an empty staged slot removes its original
location and copies the held 16-byte record into that slot. Staged ownership is
therefore real, not just a preview pointer.

The native currency path then works in distinct steps:

1. State 17 copies held currency into manager `+0x134`, removes the original
   stack or subtracts the reserved quantity, clears the held record, and enters
   state 18. This is a **reservation**, since cancellation can return it.
2. State 18 No/B calls the bag-add routine for that reserved record, clears its
   kind, and returns to the bag. The displayed source draft and JP calls do not
   establish a rollback guarantee if bag insertion fails.
3. State 18 Yes clears the readiness flag, enters state 19 and removes staged
   location `(16, 3)` at `0x0808012E`. This is the **actual currency charge**;
   it happens before the delayed forge result.
4. State 19 waits for manager `+0x0C` to become nonzero. At
   `0x08080192` it calls the random generator. It then removes staged locations
   `(16, 0)`, `(16, 1)` and `(16, 2)` at `0x0808019A`, `0x080801A2` and
   `0x080801AA`, finds a free bag location, and calls bag-add for the result at
   `0x080801B8`. That caller does not test the bag-add return value.

The generator is not a pure preview function: its final code reads and updates
a saved forge accumulator at saved-state `+0x74` (verified load at
`0x0808507C`). Calling it for a deterministic soul upgrade would introduce RNG
and unrelated saved-state changes.

## Closing the native forge

The outer forge menu returns remaining staged input records to the bag.
JP `0x08083920` calls bag-add; on failure its branch invokes a field-item
creation path at `0x08083958`, rather than deleting that staged input silently.
The loop covers the three input slots. A remaining reserved currency record is
also passed to bag-add at `0x08083976`, without the same visible failure branch.

For the proposed feature, returning an upgraded weapon to the first staged
slot keeps ownership explicit and avoids depending on a free bag slot during
the commit. Native close behavior can then recover that weapon. It does not
automatically mean re-equipping the original slot; that is a separate behavior
decision. Cancellation should preserve the soul and unchanged weapon records,
then use the existing staged-item recovery path.

## Existing repair-edition navigation difference

At ROM `0x7FF84`, original PGCG contains `40 20` (`movs r0, #0x40`, Up),
while the repair edition contains `20 20` (`movs r0, #0x20`, Left).
The preceding state-17 branch already checks Left at `0x0807FF60` and exits
that path. Consequently the repair edition's second Left branch is unreachable
for ordinary input. The original Up branch restores slot-selection state 16,
cursor 1; the repair edition disables that navigation route. This is a static
regression candidate, not yet a separate runtime acceptance result.

## Transaction pseudocode for review

```text
recognize the exact ordered weapon / empty / soul layout
check native item classes, soul level and numeric upgrade range
show a deterministic preview without changing either item
on cancel: leave staged weapon and soul unchanged
on confirmation:
    revalidate current staged records and expected upgrade result
    prepare a full copied weapon record with only the reviewed numeric field changed
    enter a non-yielding commit with no RNG and no bag allocation
    replace first staged record with upgraded weapon
    consume exactly the soul in third staged record
    clear/advance confirmation state so repeat input cannot apply twice
```

The proposed path should not call the native currency reservation/charge flow
unless a fee is explicitly selected in review. It should not call the native
three-material generator, remove all three input records, mutate the saved
forge accumulator, or depend on an unchecked result insertion. Numeric-field
semantics and limits are investigated separately; no offset is selected here
merely from the displayed suffix wording.
