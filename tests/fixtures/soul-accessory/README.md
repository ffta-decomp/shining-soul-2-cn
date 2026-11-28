# Generated second-accessory battery fixtures

These two 65,536-byte test battery saves were explicitly authorized for the
repository, including public distribution authorized on 2026-11-28. They are generated fixtures, not an existing user's save.
The matching combined ROM hash and complete provenance are in `manifest.json`.

`before.sav` has two controlled rings in bag indices 7 and 8: kind 6, definition
41 and definition 40. Both equipment positions are empty. Ordinary inventory
button inputs equip ring 41 into the former Soul position and ring 40 into the
original ring position. `after.sav` retains both equipped records and removes
both bag copies through native ownership operations. The new position keeps
Soul activation bytes cleared; the original ring uses its native active flag.

Both saves were written by the actual game save-and-quit menu. Each was then
loaded in a new emulator process using only the selected ROM, a private copy
of the battery, and normal title/continue inputs. No state file or RAM writes
were used in either cold verification. Native stat-buffer instruction traces
confirm that both rings apply once: modifier offset 0 increases by 13, base
offset 2 by 8, and base offset 0x14 by 40. The manifest also records the separate
none/original-only/new-only/both controlled comparisons.

Rare items were introduced through explicitly recorded RAM edits before the
native saves; original natural states remain in the private evidence folder.
No ROM, text, font, image, state file or RAM dump is included here. Preserve
these originals and test using battery copies. Emulator persistence does not
establish physical-cartridge or multiplayer behavior.
