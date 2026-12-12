# AU2P gameplay implementation

The build authenticates the 16 MiB `AU2P` revision 0 ROM with SHA-256
`e5c64a1740263e9b26120e487f3688fbbf7b3954a2c043c0d84c333df467e0b2`.
The patch payload begins at ROM offset `0x01E00000` in the expanded 32 MiB
image. The linker rejects writable payload sections. Hook installers check
the retail bytes before each write. The tables below use GBA CPU addresses.

| Feature | Hook and data | Behavior |
| --- | --- | --- |
| Health bars | Sprite queue `08009014`. Enemy pool at `030056F4`, mask at `030056FC`, stride `0x2E0`; HP at actor `+0x5C`, max at `+0x1D6`. | Uses the game's frame-local OBJ and copy queues. Map 1 area 7 and finalizer `08099721` identify the Goblin King. The portrait is read from the input ROM during play. The meter skips scenes or frames without the required palette and queue capacity. |
| Soul forging | Menu `0807C29C` and filtered input `0807C324`. Tray `+0x104` and soul metadata `0844EB50 + id*0xB0 + 0xA4`. | The recipe requires an eligible weapon, an empty middle slot and a level 1–5 soul. The native confirmation and animation run first. The patch rechecks the recipe, then updates the weapon and removes the soul. A result above +20 is rejected. |
| Second accessory | Stats `0801BBFE` and `0801BEC0`, activation `0805D190`. Character slots `+0x130` and `+0x140`. | Both accessory records use the native stat accumulation path. The patch reuses the original Soul slot and suppresses its old HUD and activation. |
| Consumable stacks | Add `0805AB20`, field space check `08068700`, icon `0805FC80`, remove veneer `08080E58`. Full hook list in [`item_stack_hooks.py`](../tools/item_stack_hooks.py). | Eligible 16-byte consumable records store 2–9 as `0x534B3900 + count` at `+4`. Native singles retain their original representation. Quest items and mismatched item flags keep native behavior. Full bags reject incoming quantities that cannot fit. |
| Title Info | Title input `08002878`, init `08002A60`, shared frame hook `08009014`. | The pages use authored lettering in ROM and reuse the title OBJ queue. The optional panel uses two additional bytes in the title context. |

The native AU2P Flash writer `0807A124` and reader `0807A20C` are unchanged.
Each owner uses a pair of 4 KiB sectors. The primary and associated payloads
end at `+0xCA4` and `+0x51C`, respectively, where each stores its complemented
byte sum. The stacks, forge and accessory paths use existing item records.
These changes add no persistent WRAM buffer.

## Quick checks

1. Start a new game. Pick up an eligible consumable with several partial stacks
   in a full bag, then check that the last partial stack received the item.
   Try a full set of capped stacks and verify that the extra pickup stays on
   the ground. Split a stack, use one on an injured player, sell one and discard
   one. Save and reload the actual Flash file in a fresh emulator process.
2. Equip two accessories and check the status values. At the forge try a
   compatible weapon and a level 2 soul. Cancel a confirmation, then confirm
   and check that the weapon gained +2 and the soul was consumed. A filled
   middle slot should block the soul recipe.
3. Check a normal enemy and the Goblin King at two HP values. The fill should
   change. The boss caption should stay in place, and opening a menu should
   hide the boss meter.
4. With `--info`, press Select on the title screen, page down and use B to
   return to the original title. On the default build, Select leaves the
   original title in place.

## 参考项目与致谢

感谢 [MatyMeatBoy/SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp) 的维护者及所有贡献者。该项目对《Shining Soul II》欧版 AU2P 的反编译与源码重建，为本项目的原生行为分析、伤害公式核对、怪物数据整理及增强功能验证提供了重要参考。

本项目的汉化与增强由 BHE 维护，并非上游官方发行，也不表示获得上游背书。原游戏权利归原权利人；引用或复用第三方成果时，应保留其署名、来源及适用许可证。本项目对新增成果的声明不覆盖原游戏或第三方成果。
