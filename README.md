# 光明之魂 2：C 补丁与 ROM 研究

已实现独立 C/ASM 补丁构建框架，以及首版怪物头顶血条。
默认研究基底为 **PGCG + suni007 简体修复版**（32 MiB，`AU2J`），
原版 PGCG 简体另有配置，可用于对照和原样构建。

血条读取怪物原生当前／最大 HP，通过原生 OAM 和图块复制队列绘制。
首只史莱姆实测 `60 → 50 → 40`，绿色填充依次为 `24 → 20 → 16` 像素；
状态菜单和死亡后不显示，返回场景后恢复。当前是首战验证的原型，
尚未覆盖其他地图、Boss、隐身／闪烁规则、联机及实体硬件。

## 构建

需要 Python 3、支持 ARM 的 Clang，以及 `arm-none-eabi-` GNU binutils。
所有 ROM 和构建产物放在项目目录之外；输出目录必须尚不存在。

```sh
python3 tools/build.py --mode patch \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-healthbar.json \
  --output-dir /path/to/new-healthbar-build

python3 tools/build.py --mode baseline \
  --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc.json \
  --output-dir /path/to/new-baseline-build

python3 -B -m unittest discover -s tests -v
python3 -B tools/generate_healthbar_tiles.py --check
```

补丁构建输出修改后的 ROM、BPS、ELF、反汇编及溯源报告。
`baseline` 模式输出与输入逐字节相同。构建器核对完整 ROM 哈希、注入区原始内容、
hook 原始字节及写入范围，拒绝覆盖已有输出，并验证 BPS 回放。
`bindings` 仅用于绝对数据符号；原生函数必须用带正确指令集类型的 ASM 桥调用。

## 项目内容

- `engine/`：血条 C 逻辑、ARM/Thumb 桥接和自行生成的条形图块。
- `config/profiles/`：四个输入版本及简体血条原型的独立配置。
- `tools/`：ROM 分析、交叉编译、BPS、隔离模拟器和回放工具。
- `tests/replays/`：从冷启动到首战、伤害、菜单和击杀的输入路线。

修复版的约 9.5 万变化字节主要集中在资源流；实际代码／指针变化仅 14 字节，
扩容区域另有两段既有修复代码。具体证据及尚未确定的语义见
[ROM 结构分析](docs/rom-structure.md)。
扩容布局、保存前的落地道具同步、两段新增 Thumb 指令和每个入口改写，
另见[修复版逐项差异](docs/repair-edition-diff.md)与
[资源控制流改写](docs/repair-resource-analysis.md)。

更多记录：[构建流程](docs/patch-build-plan.md)、
[血量字段和 hook](docs/enemy-hp-trace.md)、
[模拟器验证](docs/emulator-testing.md)、
[后续功能](docs/feature-requests.md)。

原始压缩包保持不变。ROM、游戏资源、字体、截图和生成补丁均不进入 Git 或源码包。
仅允许提交经授权、带生成说明与哈希的 `tests/fixtures/soul-forge/` 专用测试 `.sav`；
其他存档、即时状态及内存转储留在外部目录。
