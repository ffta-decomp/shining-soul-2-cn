# 光明之魂 2：简体版补丁

项目公开源代码：[ffta-decomp/shining-soul-2-cn](https://github.com/ffta-decomp/shining-soul-2-cn)。仓库及 Git 历史不含 ROM 本体、生成补丁或提取资源。

提供两个独立功能补丁，均使用 **PGCG + suni007 简体修复版**作为输入。
**二选一直接构建，不可互相叠加。** 仓库浏览器保留各角色自己的仓库，不合并存档。

## GEAR05：血条、魂强化和双饰品

- 怪物头顶显示血条，随原生 HP 变化。
- 打造台第一格放武器，第二格留空，第三格放魂；确认后消耗魂，武器 `+N` 增加魂的等级。上限 20，超限或取消不会消耗物品，不收额外金币。
- 原魂装备位改为第二饰品位，两个饰品同时生效；魂召唤及其 HUD 量表关闭。已有装备魂可取回背包，用于强化。
- 两个饰品槽统一使用原生饰品栏的空槽底图和 ACC 标签；装备图标、拿取手势与光标也保持对齐，背包、商店、银行和打造界面均已验证。

GEAR05 已回归验证首战血条、魂强化正例、饰品显示与双属性，以及原生保存后的新进程电池 SAV 冷读。拒绝／取消规则有既有模拟器记录和当前 C 测试覆盖。强化稀有输入使用明确标记的受控测试物品；其余武器字节、金币和锻造累计值保持不变。
详情见[魂强化](docs/soul-forging-plan.md)、[第二饰品](docs/soul-accessory.md)和[血条验证](docs/emulator-testing.md)。

![统一后的两个饰品空槽](docs/screenshots/gear-accessory-empty.png)

![双饰品装备及对齐](docs/screenshots/gear-accessory-equipped.png)

[实现细节与交接](docs/implementation-handoff.md)：双饰品结算、预览处理、魂强化事务及验证边界。

## 独立仓库浏览器

在银行界面用 **L / R** 浏览已创建角色及其解锁的仓库页，按原生 **A** 拿取／放入、**B** 取消或退出。

- 中间间隙的小头像和数字 **1–8** 表示仓库所属角色；右侧原生数字 **1–5** 始终是该角色的分页。
- 可以手持背包物品切换角色后存入。手持仓库物品时先放下或取消，再跨角色；此时 L/R 只在原角色的页内循环。
- 未创建／无效角色不可用；只能扩容当前游玩角色的仓库，浏览其他角色时禁止购买新页。
- 保留原生 64 KiB SAV 布局及个人进度。外角色只回写仓库与校验；普通保存前的更改保留在内存中，逐帧不读取 Flash。

头像版 **09 已通过精确候选的模拟器验收**：旧双角色 SAV 冷启动、头像／编号切换、1–5 页、手持物品规则、跨角色存取、正常保存及双方独立电池冷读均通过；外角色其他数据不变。两次独立构建的 ROM、payload 和 BPS 逐字节一致。
测试使用受控 NPC 回调进入完整原生银行界面，后续存取和保存使用真实按键，不声称自然行走路线验收。
[存储与兼容性说明](docs/warehouse-browser.md) · [UI 与控制](docs/warehouse-browser-ui-analysis.md) · [头像资源](docs/warehouse-avatar.md)

以下为已验收头像版的实际游戏截图，右侧页码与所属角色分别显示：

![角色 1 的仓库](docs/screenshots/warehouse-owner-1.png)

![角色 2 的仓库](docs/screenshots/warehouse-owner-2.png)

![五页仓库布局](docs/screenshots/warehouse-five-pages.png)

截图须绑定最终通过验收的同一 ROM；具体来源见[截图记录](docs/screenshots/README.md)。

## 构建与版本

需要 Python 3、支持 ARM 的 Clang 和 `arm-none-eabi-` GNU binutils。ROM 与输出放在项目外，输出目录须尚不存在。

```sh
# GEAR 功能包
python3 tools/build.py --mode patch --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-enhancements.json \
  --output-dir /path/to/new-gear-build

# 独立仓库浏览器：同样从原始修复版构建
python3 tools/build.py --mode patch --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-warehouse-browser.json \
  --output-dir /path/to/new-browser-build

python3 -B -m unittest discover -s tests -v
```

构建器检查输入哈希、原始 hook 字节、写入范围及 BPS 回放；`baseline` 模式逐字节保留输入。
当前记录的 SHA-256：

| 版本 | SHA-256 |
| --- | --- |
| 原始修复版输入，32 MiB / AU2J | `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` |
| GEAR05 | `90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1` |
| 仓库头像版 09 | `f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4` |

53 项主机测试覆盖构建、资源边界、物品与仓库策略等；头像准备另核验了真实 ROM 的 9 职业 × 16 配色，共 144 组。这些检查不等于游戏画面、真实保存或硬件验收。其他地图、Boss、全部装备组合、联机及实体卡带仍未全面验证。

## 资料与资源边界

[ROM 结构](docs/rom-structure.md) · [修复版逐项差异](docs/repair-edition-diff.md) · [资源控制流](docs/repair-resource-analysis.md) · [构建流程](docs/patch-build-plan.md) · [功能与证据状态](docs/feature-requests.md)

ROM、提取的文字／字体／图块、字体图集、即时状态、内存转储、任意截图及生成补丁不进入 Git 或源码包。用户已明确授权两类有限例外：

- 专用生成测试 SAV（已明确授权公开，不含已有用户进度）：仅限 `tests/fixtures/soul-forge/`、`soul-accessory/`、`warehouse-browser/`，随附 manifest；不来自已有用户进度，测试应使用副本。
- README 使用的上述五张精选真实截图：仅限 `docs/screenshots/` 中列明的文件及来源记录；此授权不涵盖其他游戏资源或任意捕获。

原版 PGCG 简体保留独立对照配置。历史候选、原始测试 SAV 及各自证据保持区分；模拟器保存／冷读成功不等于实体卡带或联机支持。
