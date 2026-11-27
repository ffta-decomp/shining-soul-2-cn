# 光明之魂 2：C 补丁与 ROM 研究

当前有两个独立补丁，均以 **PGCG + suni007 简体修复版**为输入。

| 补丁 | 内容 | 验证状态 |
| --- | --- | --- |
| GEAR03 | 怪物血条、魂强化武器、魂装备位改第二饰品位 | 已完成指定模拟器路线、原生装备与存档冷启动验证；具体边界见下文 |
| 仓库浏览器 05 | 浏览同一 SAV 内已创建角色各自的仓库 | 旧 SAV 冷启动、原生 UI 跨角色存取、保存及双方新进程冷读通过 |

**两个补丁都直接应用于原始修复版，不可互相叠加。** 仓库浏览器不包含 GEAR 功能，
也不采用此前实验性的“全局合并仓库”存档格式。原版 PGCG 简体另有对照配置。

输入 ROM 为 32 MiB、`AU2J`，SHA-256：
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`。

## 已验证的 GEAR03

候选 ROM SHA-256：
`5812113d179fb1fd858ff30273a227249bf8fb2c64f4cb43eabb7b641f67200e`。

- 血条：从冷启动进入首战，史莱姆 HP `60 → 50 → 40`，填充 `24 → 20 → 16` 像素；菜单、恢复场景和死亡路径已回放。
- 魂强化：第一格武器、中间空、第三格魂，按魂等级增加 `+N`，上限 20，超限拒绝；已回放 `+3 + 二级魂 → +5`、无后缀升级、取消及无效输入。
- 第二饰品：通过原生按键将两枚戒指分别装备到新旧槽位；原生属性追踪证明两者同时生效。游戏原生保存后，分别在新模拟器进程中仅载入 ROM 和电池 SAV，确认装备与双属性保留。
- 背包魂栏复用原生 ACC 标签，魂激活及 HUD 魂量表关闭；旧魂记录可取回背包。

魂强化提交到 Git 的前后测试 SAV，其原生保存／冷启动证据属于更早的 forge02 候选
`52b0b90b3129f078010dc1a50b2db231247034a0445a64660d86aff609621a93`。
GEAR03 现已另行完成强化结果的原生保存／新核心冷启动：显式载入对应电池 SAV，
复用该候选已捕获的正向强化 CPU/RAM 场景，用原生按键收回武器并保存；
新进程仅载入生成的 SAV，确认 `+5`、魂已消耗、其余 15 字节、400 金币及锻造累计值均保留。
新 SAV SHA-256 为 `64a968a69ce363da71c4c2e1e771453d4c80c8f4dff4b90f986f933d8c71926d`，
记录见[强化测试 manifest](tests/fixtures/soul-forge/manifest.json)。旧测试 SAV 保持原样。

其他地图、Boss、隐身／闪烁规则、全部饰品、联机和实体硬件尚未全面验收。
参见[血条验证](docs/emulator-testing.md)、[魂强化](docs/soul-forging-plan.md)、
[第二饰品](docs/soul-accessory.md)。

## 独立仓库浏览器

候选 05 ROM SHA-256：
`1bd3e33939d7c1d6df653cb3f88dbd531ef693d355ad746b90e91de61550e364`。

每个角色保留自己的原生仓库；L/R 浏览已创建角色及其解锁页，未创建／无效角色不可用。
右侧数字是当前角色的仓库分页；底部 `2 Pam 1/2` 表示角色 2 Pam 的第 1／2 页。
灰色页码可能只是未选中，不代表第二个角色。
设计保留原生 64 KiB SAV 布局，外角色只回写其仓库及原生校验，不覆盖个人进度。
采用角色持有的紧凑上下文与按需脏缓存，逐帧操作不读取 Flash。
已用原版生成的双角色旧 SAV 验证：A 存食物到 B 仓库、取回 B 草药，原生保存后双方分别在新进程仅加载电池 SAV，物品正确保留；外角色其他数据逐字节不变。
测试通过受控 NPC 回调进入完整原生银行界面，后续存取和保存均为真实按键；不声称自然行走路线验收。
参见[仓库设计](docs/warehouse-browser.md)和[原生 UI 分析](docs/warehouse-browser-ui-analysis.md)。

## 构建

需要 Python 3、支持 ARM 的 Clang，以及 `arm-none-eabi-` GNU binutils。
所有 ROM 和构建产物放在项目目录之外；输出目录必须尚不存在。

```sh
# GEAR 功能包
python3 tools/build.py --mode patch \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-enhancements.json \
  --output-dir /path/to/new-gear-build

# 独立仓库浏览器：同样使用原始修复版输入
python3 tools/build.py --mode patch \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-warehouse-browser.json \
  --output-dir /path/to/new-browser-build

python3 -B -m unittest discover -s tests -v
python3 -B tools/generate_healthbar_tiles.py --check
```

构建输出修改后的 ROM、BPS、ELF、反汇编及溯源报告。`baseline` 模式逐字节保留输入。
构建器验证完整输入哈希、注入区、hook 原始字节、写入范围及 BPS 回放。
原生函数通过带正确指令集类型的 ASM/BX 桥调用。

## 研究与资源边界

保留[初步结构分析](docs/rom-structure.md)、[修复版逐项差异](docs/repair-edition-diff.md)、
[资源控制流改写](docs/repair-resource-analysis.md)、[构建流程](docs/patch-build-plan.md)、
[功能状态](docs/feature-requests.md)及各功能的历史调查记录。

ROM、提取的文字／字体／资源、截图、即时状态、内存转储和生成补丁不进入 Git 或源码包。
用户明确授权的专用测试电池 SAV 是例外：仅限
[`tests/fixtures/soul-forge/`](tests/fixtures/soul-forge/README.md) 和
[`tests/fixtures/soul-accessory/`](tests/fixtures/soul-accessory/README.md) 和
[`tests/fixtures/warehouse-browser/`](tests/fixtures/warehouse-browser/README.md)，
随文件提供生成说明、受控输入、候选哈希及冷启动证据；它们不来自已有用户进度。
测试应使用副本。模拟器原生保存与冷启动成功不等于实体卡带或联机验收。
