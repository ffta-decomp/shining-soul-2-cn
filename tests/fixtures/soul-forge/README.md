# Generated soul-forging battery fixtures

The owner explicitly authorized committing these two generated **test saves**
to the project; public distribution was separately authorized on 2026-11-28. They are not copies of an existing user's progress.
Both files are native 65,536-byte battery saves, not emulator save states.
No ROM, extracted text, font, screenshot or RAM capture is included here.

`before.sav` contains the default new-game Warrior, level 2, with a controlled
starter weapon at bag index 5 with numeric enhancement +3, a level-2 soul at
bag index 6, and 400 gold. The rare test inputs were injected into two empty
bag slots in a separately preserved naturally reached forge scene. The game
then wrote the fixture through its normal save-and-quit menu. A fresh emulator
process loaded only the ROM and battery, followed ordinary title/continue
inputs, and verified both item records without state loading or RAM edits.

`after.sav` was written by the game's same native save menu after actual forge
button inputs: weapon in the first tray slot, empty middle slot, soul in the
third, Yes confirmation and normal animation. The resulting weapon was picked
up and returned to bag index 5. A new emulator process cold-loaded the battery
and verified +5, the consumed soul, unchanged 400 gold and unchanged saved forge
accumulator. The other 15 bytes of the weapon record are identical to before.

The complete hashes, exact 16-byte records, controlled RAM edits, ROM and
emulator identities, native writer and fresh-process reload provenance are in
`manifest.json`. The operation was validated on the exact candidate recorded
there; later source changes require their own regression checks. Native clear
operations may leave non-kind bytes in an empty item slot: the after soul
record retains its old definition ID but has kind zero and is not owned.

Preserve these originals when testing. Give the emulator a separate battery
copy and use the matching pinned Simplified Chinese game input/build. The
fixtures establish emulator save persistence, not physical cartridge or
multiplayer behavior.

A later exact-GEAR03 native-save/fresh-core check is recorded separately in
`manifest.json` under `gear03_persistence_verification`. It explicitly loaded
this before battery and the existing GEAR03 positive-result CPU/RAM fixture,
returned the weapon with native buttons, and wrote a new external battery.
Its cold process loaded only that ROM/battery pair and retained +5, the consumed
soul, other 15 weapon bytes, 400 gold and accumulator 20000. The original two
committed battery files above still belong to forge02 and are unchanged.
