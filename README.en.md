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

## References and acknowledgments

Thank you to the maintainers and all contributors of [MatyMeatBoy/SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp). Its decompilation and source reconstruction of the European AU2P release of *Shining Soul II* provide an important reference for native behavior analysis, damage formula checks, enemy data, and verification of enhancements.

BHE maintains this translation and enhancement project independently. It is not an official upstream release or an endorsement by the upstream authors. The original game remains the property of its rights holders. Third-party work retains its attribution, source, and applicable license; this project's statements about its own additions do not supersede those rights or terms.

## Plus releases

[Plus 0.7A(261212) HTML/BPS patches](https://github.com/ffta-decomp/shining-soul-2-cn/releases/tag/plus-0.7A-261212) provide separate European multilingual and Chinese editions. Both require an original European AU2P Rev 0 ROM. Each offline HTML tool applies its embedded patch or exports BPS without a ROM. No ROMs or saves are distributed. See the [bilingual Plus guide](https://ffta-decomp.github.io/shining-soul-2-cn/plus.en.html?lang=en) for controls and edition scope. The build command above continues to describe the existing public gameplay patch; consult the corresponding release notes for the complete Plus feature set.

[Starting-name rewards](docs/name-rewards.en.md) · [Online table](https://ffta-decomp.github.io/shining-soul-2-cn/name-rewards.en.html?lang=en)
