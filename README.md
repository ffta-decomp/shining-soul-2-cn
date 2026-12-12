# 光明之魂 2 欧版玩法补丁

适用于《Shining Soul II》欧版原版 `AU2P` Rev 0，保留原版语言与起名界面。游戏内验收使用英文。

| 功能 | 操作 |
| --- | --- |
| 消耗品堆叠 | 拿起同类消耗品后放到一起，每格最多 9 个。拾取和购买时优先补最后一个未满的同类堆。图标右下角显示数量，拿起时可拆分。使用、出售或丢弃每次消耗一个。原角色仓库支持存入整堆。 |
| 怪物血条 | 小怪头顶显示血条。第一关的哥布林之王使用屏幕底部大血条，附英文名称，调色板可用时显示原版头像。 |
| 魂打造与双饰品 | 原魂栏改为第二个饰品栏。打造台第一格放武器，第二格留空，第三格放魂。确定后消耗魂，按魂等级增加武器强化值。 |
| 补丁信息 | 构建时加 `--info`，到标题画面按 Select 可查看作者、功能和构建信息。 |

日版汉化基底上的原补丁、跨角色仓库及其文档在 [`jpcn/`](jpcn/README.md)。

## 构建

需要 Python 3.10+、支持 ARM 的 Clang 和 GNU Arm Embedded binutils
（`arm-none-eabi-ld`、`objcopy`、`nm`）。传入自己的 `.gba`，或只含一个 `.gba` 的 ZIP。

```sh
python3 tools/build.py --rom /path/to/au2p.gba --output-dir build/eu
```

输出目录包含 `.bps`、本地测试用的 `.gba` 和 SHA-256 报告 `build.json`。
加 `--no-item-stacks` 可关闭堆叠。构建器校验欧版原版输入和各处原始指令，
再用生成的 BPS 回打一次并比较完整 ROM。

原版欧版存档可直接读入。第一次使用前复制一份 SAV。
含堆叠的存档继续用启用了堆叠的补丁读写。
[实现与验证](docs/au2p-gameplay.md) · [English](README.en.md)

## 普通版与 Plus 网站

[在线工具与说明](https://ffta-decomp.github.io/shining-soul-2-cn/)提供八职业人物与伤害计算器，以及普通／困难分开的完整怪物数值表。计算器保留原版和 Plus 修正选项。网站源代码在 `site/`，构建与协作规则见 [AGENTS.md](AGENTS.md)。网站中的 Plus 说明不代表本仓库现有 ROM 构建已经集成全部增强功能。

## 参考项目与致谢

感谢 [MatyMeatBoy/SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp) 的维护者及所有贡献者。该项目对《Shining Soul II》欧版 AU2P 的反编译与源码重建，为本项目的原生行为分析、伤害公式核对、怪物数据整理及增强功能验证提供了重要参考。

本项目的汉化与增强由 BHE 维护，并非上游官方发行，也不表示获得上游背书。原游戏权利归原权利人；引用或复用第三方成果时，应保留其署名、来源及适用许可证。本项目对新增成果的声明不覆盖原游戏或第三方成果。

## Plus 发行补丁

[Plus 0.7A(261212) HTML／BPS](https://github.com/ffta-decomp/shining-soul-2-cn/releases/tag/plus-0.7A-261212) 分为欧版多语言增强与中文专用增强，两版都需要原版欧版 AU2P Rev 0。HTML 在本机应用补丁，也可直接导出内置 BPS；发行不包含 ROM 或存档。功能、操作及两个独立版本的范围见[双语网站](https://ffta-decomp.github.io/shining-soul-2-cn/plus.html)。本 README 前述构建入口仍对应公库原有玩法补丁，完整 Plus 发行的功能范围以对应发行说明为准。

[命名奖励完整文档](docs/name-rewards.md) · [在线奖励表](https://ffta-decomp.github.io/shining-soul-2-cn/name-rewards.html)
