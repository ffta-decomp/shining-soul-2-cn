# Title Info UI

The combined profile enables Info by default. On Press Start, **Select** opens;
Up/Down or L/R changes About/Authors/Features/Build; A advances, B closes.
After Start, native selection behavior remains. Build with `--disable-info` to
omit Info code, page data and all five title installation sites.

Combined ROM: `c4337dae9107b3f7d2ee229494df42cca138b84c1a7ed0ef4d20f92fd6197512`.
Info-off ROM: `dd87f107a27880293a6a9ce8dc192429e50b17fdd7c75bad4b02f5500b398ac8`.
Both use the authenticated repaired SC baseline in [ROM structure](rom-structure.md).

## Implementation and ownership

`config/info.json` separates patch author bhe from PGCG base and suni007 repair
credits. `tools/build_info.py` generates feature labels and a source-content
fingerprint for the actual selected build. It renders independently authored
5×7 ASCII lettering; no FFTA source, title addresses, game font or extracted
asset is copied. Overlong text or unsupported glyphs fail the build.

| Native binding | Installed behavior |
| --- | --- |
| `080024B4` / `08002808` | Title task / starter |
| `030028B0` | Task control; allocation pointer at `+20`, active flag at `+8` |
| `0800280A`, `8020→8220` | Allocation 512→520 bytes; original stack top stays base `+1FC` |
| `08002814` / pointer `08002818` | Initialize signature/state at base `+200/+204`; replay native setup, resume `0800281D` |
| `08002628` / pointer `0800262C` | Input bridge; consumed modal frame resumes `080026AB`; native paths resume `08002695/08002631` |
| `030013C4` / `030013A8` | Pressed keys / directional repeat; `030013C0` is a timer, not keys |
| `08008B18` | Existing combined frame bridge calls `TitleInfoDraw`; no competing frame hook |

C calls align SP to eight bytes and restore exact native SP/registers. Context
access requires an allocated, reciprocal native heap span of at least 520 bytes
and the signature. Old CPU/RAM snapshots are not a valid substitute for cold boot.
Only the eight-byte title tail is added: no RAM framebuffer or other allocation.

Four pre-rendered pages occupy 80 KiB ROM. Each frame queues one 20,480-byte
aligned copy and forty 32×32 objects for a padded 256×160 surface, visible at
240×160. ROM sources remain valid through VBlank. Preflight requires OAM count
<=88, tile cursor <=384, queue count <400, OBJ base `06010000`, 1D OBJ mapping
and palette14 colors 1=`24E0`, 15=`FFFF`. Any failure refuses opening or closes
the modal; it never traps input behind an invisible page.

No BG, palette or font memory is rewritten. After successful preflight, existing
Press Start objects are hidden for that frame so their lower OAM indices cannot
cover Info; affine attribute 3 remains untouched. Native emission rebuilds them
when closed. Unused memory/palette leftovers are never treated as ownership.

## Acceptance and limits

Exact Info-on cold boot passed four pages, L/R reversal, B close, ten open/close
cycles, Start/Continue, character selection and entry into the world. Allocation
stayed 520 bytes; free heap payload stayed 251,800 bytes. Closed-title pixels and
native Press Start tiles matched an independent equal-duration idle run exactly.
Info-off Select3/release60 matched idle63 in pixels, full VRAM, OAM and palette;
allocation stayed 512 bytes and Start worked. No state input or RAM edits were
used. Build tests verify Info-off original title bytes, no linked Info pages/code,
BPS replay, reproducibility and unchanged legacy GEAR05/warehouse09 hashes.

These are emulator results. Host execution time showed no abnormal pause, but
GBA VBlank transfer cycles and physical hardware timing have not been measured.
See [testing](emulator-testing.md) for combined gameplay/save acceptance and
[distribution](distribution.md) for capture/resource restrictions.
