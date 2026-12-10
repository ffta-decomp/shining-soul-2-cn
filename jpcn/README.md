# 光明之魂 2：简体版补丁

[源代码](https://github.com/ffta-decomp/shining-soul-2-cn)。输入为 **PGCG + suni007 简体修复版**；ROM、提取资源和生成补丁均不随源码分发。

## 功能与操作

| 功能 | 操作与限制 |
| --- | --- |
| 怪物血条 | 受击时可观察头顶血条随原生 HP 改变。 |
| 双饰品 | 原魂装备位改为第二个 ACC 槽，两个饰品按原生流程分别结算。旧装备魂可取回；魂召唤关闭。 |
| 魂强化 | 打造台：第一格武器、第二格空、第三格魂。确认消耗魂，武器 +N 增加魂等级；上限 +20，无额外金币。 |
| Info（可选） | 标题页按 Select 打开，方向键或 L/R 切页，B 返回。显示作者、底版来源、功能和构建标识。 |
| 跨角色仓库 | 银行中 L/R 翻页，同时按 L＋R 可直接打开下一位已创建角色的第 1 页。A 存取，B 取消或退出。中间头像及 1–8 表示角色，右侧 1–5 表示该角色的页码。 |

仓库保留各角色独立存储，兼容原生 64 KiB SAV。背包手持物品可跨角色存入；从仓库拿起的物品须先放下或取消再跨角色。未创建角色不可访问，不能替其他角色购买仓库页。修改需正常存档才会写回；请保留原 SAV 备份。

反例：强化结果超过 +20、槽位不符或取消确认时不消耗物品；仓库无效、容量不足或分配失败时应拒绝操作，不能靠丢弃待保存缓存释放内存。

![双饰品](docs/screenshots/gear-accessory-equipped.png)

![仓库所属角色](docs/screenshots/warehouse-owner-2.png)

其余布局及来源见[截图记录](docs/screenshots/README.md)。这些截图来自已验收的独立版本，不是尚未验收的合并版。

## 构建

需要 Python 3、支持 ARM 的 Clang 和 `arm-none-eabi-` GNU binutils。输入与输出放在项目外，输出目录须尚不存在。

```sh
python3 tools/build.py --mode patch --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-combined.json \
  --output-dir /path/to/new-build

python3 -B -m unittest discover -s tests -v
```

**COMBINED01 将上述功能放在同一个补丁中**，统一共用挂点，从原始修复版一次构建。Info 默认开启，构建时加 `--disable-info` 可移除其代码、页面和标题挂点；作者等内容修改 `config/info.json`。首版使用独立绘制的 ASCII 字体，字母显示为大写。

仓库干净关闭后释放动态状态；有未保存改动时保留至存档成功。常驻增量为仓库 8 B、Info 8 B；仓库状态按需 480 B，每个修改的外角色另需 1200 B。浏览/保存临时缓冲 4 KiB，读档 5408 B，用后释放；这些数字不含原生分配头和游戏自身 UI。

GEAR05 可用于复现旧装备补丁，独立仓库配置也包含新的 L＋R 快捷切换。**不要直接叠加旧 BPS**。合并版已通过同一进程装备→仓库存取→魂强化→原生保存，以及双方新进程电池 SAV 冷读。

输入 SHA-256：`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`（32 MiB / AU2J）。构建器验证输入哈希、原指令、写入范围及 BPS 回放；`baseline` 模式保持输入逐字节一致。

## 开发与验证

- [第四版改动与体验评估（2026-11-28）](docs/hackrom-v4-assessment-2026-11-28.md)
- [六项改版目标：结构、字节证据与复现](docs/hack-research.md)
- [关键代码、地址与内存生命周期](docs/implementation-handoff.md)
- [ROM 结构与修复版差异：32 MiB 中放了什么](docs/rom-structure.md)
- [验收步骤、正反例与已知边界](docs/emulator-testing.md)
- [Info 操作与接入](docs/title-info-analysis.md)
- [源码分发边界](docs/distribution.md)

主机测试、模拟器实际保存/冷读和实体卡带验收分别记录。全部装备特效组合、地图、Boss、联机及实体卡带尚未全面验证。只提交经授权的六份生成测试 SAV 和五张精选截图，来源各自有 manifest；测试请使用副本。其他 ROM、字体、图块、即时状态和转储不得进入 Git。
