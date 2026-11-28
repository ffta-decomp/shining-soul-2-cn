# Title Info UI: pending review

No Info hook or renderer is installed in either accepted profile. Proposed
controls: Select on Press Start opens; B closes; Up/Down or L/R changes page,
A advances overflow. Catalogue: About, Authors, Features, Build. Credits would
distinguish `Patch: bhe`, `Base: PGCG`, `Repair: suni007`; generated profile/build
labels must describe only the selected profile. A combined patch is also pending
review and must not be listed as an existing feature.

## Verified native boundary

Actual bindings use repaired SC SHA-256
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.

| Role | JP-derived SC address / fact |
| --- | --- |
| Title task / starter | `080024B4` / `08002808` |
| Task control / selection | `030028B0` / `030028D8` |
| Input loop | `08002628..080026F0`; started/running in r8/r9 |
| Press Start test | `08002694..080026A8`, pressed bit 8 |
| Display shadow | `0300133C` |
| Pressed / held / directional repeat | `030013C4` / `030013AC` / `030013A8` |
| Repeat timer, not keys | `030013C0` |

Task control `+C` becomes a resume PC after Yield; it is not a stable callback
identity. Native task allocation is `200` hex bytes, stack top base `+1FC`.
Observed running SP is four modulo eight. Preserve exact SP and callee-saved
registers and align new C calls; do not borrow native locals for modal state.

Before Start, native input accepts pressed Start only. After Start, Up/Down
repeats and A select; held Start plus A has a special path to preserve. Select
bit 4 has no native title branch. Paired fresh-core runs (1,200 frames, then
Select3/release60 versus idle63) had identical complete VRAM/palette/OAM/IO;
after Start, Select also left title state unchanged. This establishes the
tested title route only, not all in-game Select combinations.

Proposed eight-byte hook `08002628` expects `4146002932D00648`. Replay:
`r1=r8; compare zero; zero→Thumb08002695; otherwise r0=030013A8→08002631`.
Open only before Start. While modal, consume its keys; closing must not leak
A/B/Start/Select into native title transitions. Failure to obtain render budget
must retain native input behavior.

## Display and resource ownership

Measured title `DISPCNT=1240`: BG1 and 1D OBJ. BG1 `1D00` uses tiles
`06000000..06004FFF` and map `0600E800..0600EFFF`. BG0 `1C08` is disabled,
but its apparent unused memory is not a lease. Press Start resource `50000`
uses three 32×16 objects, 24 tiles at `06010000..060102FF`, palette 14.
Background resource `37` loads at `08002594..0800259E`.

The preferred proposal is an opaque, host-generated OBJ surface, leaving native
BG/font/blend data untouched. A padded 256×160 4bpp page occupies 20,480 ROM
bytes and forty 32×32 objects; only 240 pixels are visible. Existing title OBJ
palette14 has color1=`24E0`, color15=`FFFF`; verify those values before use.
Zero is transparent, so opaque background must use a nonzero index.

Preflight the whole page: OAM count <=88, tile cursor <=384, queue count <400,
OBJ base `06010000`. Submit through native QueueCopy with aligned lengths and
persistent ROM sources. Compose the existing `08008B18` frame service rather
than installing competing hooks. Closing stops Info emission; verify native
unused-OAM clearing removes it. Palette/VRAM leftovers do not establish ownership.
VBlank transfer cost still requires measurement; byte-budget checks alone are
not frame-timing acceptance.

## Proposed source and memory budget

Reuse portable FFTA `patch/info/src/plugin_info_ui.c` page/input/layout logic,
not `plugin_info_title.c`, FFTA addresses or extracted FFTA fonts. A publicly
exported fixed revision and redistribution terms still need to be resolved;
local files alone are insufficient provenance. Use an independently licensed
build-time font, initially ASCII if needed. Never embed game glyphs/atlases.

Proposed files are `engine/info_title.c/.s`, authored `config/info.json` and
`tools/build_info.py`, with optional profile integration and tests. Generated
page tiles remain external build output. The current `4000`-byte payload
reservation is insufficient; enlarge only in authenticated zero fill while
preserving repair fragments `1000000..1000027` and `1000040..100005F`.

The title allocation proposal is **512+8 bytes**, retaining original stack top:
32-bit signature plus packed open/page/scroll state. Pre-rendered ROM pages
need no RAM framebuffer or BG/palette backup. This replaces the earlier
unnecessary 64-byte upper-bound proposal; neither allocation change is
implemented. No character/SAV field or Flash access is needed.

## Acceptance required after review

1. Validate source/font provenance, layout/payload bounds, deterministic builds
   and Info-off equivalence to each existing independent profile.
2. Exact-ROM cold boot: Select open, paging/overflow, B close, held/simultaneous
   keys, repeated entry and title/character-screen returns.
3. Check native stack/heap ownership, OAM/tile/queue maxima and measured frame
   timing. No persistent growth or queued-source lifetime violation.
4. New Game/Continue and native text must survive closing. Repeat ordinary native
   save and fresh-core battery-only load plus each profile's gameplay regressions.

External host-rendered previews are layout studies, not emulator acceptance.
The pinned [EU source guide](https://github.com/MatyMeatBoy/SS2Decomp/blob/42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b/src/code_08002118.c)
helped locate roles; all installed bindings must use the actual JP evidence.
