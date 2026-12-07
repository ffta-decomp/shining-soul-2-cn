# Shining Soul II EU Gameplay Patch

For the European retail ROM `AU2P`, revision 0. The original language and
naming screens are available. Runtime checks use English.

- **Consumable stacks.** Merge identical eligible items up to nine per slot.
  Pickups and purchases fill the last matching partial stack first. The item
  badge shows the count, picking up a stack lets you split it, and using,
  selling or dropping removes one. The existing character bank accepts stacks.
- **Health bars.** Enemies get overhead bars. The Goblin King has a larger
  bottom HUD with its English name and its original portrait when the palette
  is available.
- **Soul forging and dual accessories.** The Soul slot becomes a second
  accessory slot. At the forge, place a weapon in slot one and a soul in slot
  three. Leave the middle slot empty. Confirm to consume the soul and add its
  level to the weapon's enhancement.
- **Optional Info.** Build with `--info` to open credits and build information
  with Select on the title screen.

The previous Japanese patch project, including its cross-character bank, is in
[`jpcn/`](jpcn/README.en.md).

## Build

Use Python 3.10+, ARM-enabled Clang and GNU Arm Embedded binutils
(`arm-none-eabi-ld`, `objcopy`, and `nm`). Provide your own matching `.gba` or
a ZIP with one `.gba` entry.

```sh
python3 tools/build.py --rom /path/to/au2p.gba --output-dir build/eu
```

The output contains a BPS, a local test ROM and a SHA-256 report in
`build.json`. Use `--no-item-stacks` to disable the stack hooks. The builder
checks the input and the original hook bytes, then reapplies the BPS and
compares the complete output.

Retail EU save files load directly. Back up your SAV before switching. Keep
the stack feature enabled for saves containing stacks.
[Implementation and verification](docs/au2p-gameplay.md) · [简体中文](README.md)
