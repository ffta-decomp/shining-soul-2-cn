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
