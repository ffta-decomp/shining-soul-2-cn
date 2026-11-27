# Native warehouse-owner head preparation

`WarehouseAvatarPrepare(raw_class, variant, tiles128, palette16)` prepares one
16×16 owner head and its 16-color palette from native ROM resources. It performs
no allocation, Flash access, drawing, palette acquisition or persistent cache
mutation. Invalid input leaves both output buffers unchanged. Raw class 8 is
kept distinct from normalized class 6.

## Verified JP/SC bindings

Input is the fixed Simplified Chinese ROM SHA-256
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
The actual native character-selection display, ROM resources and memory captures
were inspected independently of the EU source guide.

| Binding | Actual JP location |
| --- | --- |
| Saved raw class | Character primary payload `+10`, u16 |
| Saved appearance/color | Primary payload `+12`, u16 |
| Normalized class reader | `0801DC54`; reads `+10`, maps 8→6 for gameplay |
| Selection summary class/color reads | `0807AC50/0807AC54`; copy `+10/+12` into summary bytes 1/2 |
| Selection resource table | `0843EF5C`, stride `58`, first word is sprite ID |
| Native selection initialization | `080029C2..080029D8`; raw class selects table record |
| Native sprite initializer | `08065784` |
| Main resource resolver | `08006D98`; typed Thumb import uses `08006D99` |
| Underlying resolver / primary archive | `080069C0` / `085286A0` |
| Native sprite drawing wrapper | `0806585C` → `080077F8` |

Class sprite IDs 0–8 are `5000D, 50022, 50018, 5001C, 50030, 5002B, 50014,
50026, 50086`. The initializer resolves companion categories 6 (pixel data)
and 8 (palette data) using the same low 16-bit resource index. No decompression
is needed for these verified sprite companions: pointers address native tiled
pixel data and RGB555 palette words directly.

The native selection avatars are 32×32 full-body sprites, not existing 16×16
portraits. Class-picker resources `5006B..50072` are larger illustrations and
are not used. The implementation samples the head/shoulder rectangle `(4,0)`
of size 24×20 from the first idle frame into a 16×16 result. It does not shrink
the entire body. All nine prepared heads were visually inspected in an external
atlas; no extracted graphics, palettes or atlas images are stored in source.

## Resource validation

Native metadata has a 12-byte header: frame count u16, animation count u16,
relative frame-table word and relative animation-table word. Animation entries
are 12 bytes, with frame count at `+4` and relative frame-list word at `+8`.
Idle animation 8's first list entry selects a 12-byte frame record. That frame
has object count at `+2` and relative OAM-list word at `+8`.

All nine actual idle-first frames select frame zero and contain exactly one
unflipped, non-affine 4bpp square 32×32 object using palette index zero. The
first source tile is zero in these resources. The prepare function checks these
layout requirements, frame/list bounds and source-tile bounds before writing.
The next category-5 resource bounds metadata; palette start bounds pixel data;
the next category-6 resource bounds palette data. Every actual class palette
section is exactly 512 bytes, establishing 16 complete 32-byte variants.
Variant 16 or above is refused rather than indexing the next resource.

ROM addresses must lie within the authenticated 32 MiB cartridge mapping.
Relative offsets are checked against their resource section before pointer
addition, including malformed large offsets. Output buffers must be non-null
and non-overlapping. The output tile order is the native four-tile 2×2 OBJ
layout, with transparent nibble zero preserved.

## Integration boundary and validation

The caller owns the 128-byte tile and 32-byte palette caches and must invoke
preparation only when selected appearance changes. The frame renderer must
independently reserve OAM/tile-copy capacity and acquire/release a native palette
lease; preparation grants no palette-bank ownership. `WarehouseAvatarPaletteKey(raw_class, variant)` provides the validated true
ROM palette-base key, with four-byte alignment and a complete 512-byte section.
Pass `variant` separately as the native registry selector; the selected colors
come from that base plus `variant*32`. Invalid classes, variants or palette
bounds return zero. Drawing should require successful preparation and key
validation before acquiring a lease.

`tests/test_warehouse_avatar.py` executes the actual C with synthetic native
resource layouts. It checks all 9×16 class/color combinations, the head-only
crop and OBJ output order, variant and class bounds, missing resources,
truncated metadata, bad relative offsets, bad frame indices/object counts,
affine/flip/size/palette refusal, source-tile overflow and output preservation.
An external host probe also ran this same C against all 144 combinations in
the actual pinned ROM. ARM compilation has only the expected native resolver
import and introduces no libc/division helpers. These checks establish resource
preparation; final position, OAM/palette lifetime and native emulator rendering
require separate exact-candidate acceptance.

The pinned [EU source guide](https://github.com/MatyMeatBoy/SS2Decomp/tree/42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b)
helped identify descriptor roles; every address and resource-layout claim above
was checked on the actual JP-derived SC input. Its regional addresses are not
installed as patch bindings.

## Owner indicator rendering

The final layout uses the eight-pixel passage between the active bag and the
selected warehouse: half-face at `(164,60)`, owner digit at `(164,80)`. The
right-side native page buttons and capacity-purchase position stay intact,
including five unlocked pages. Only the left eight columns of the prepared
head are displayed, per owner review. This does not consume an inventory cell
or overwrite the item-description/footer or attribute rows.

The renderer packs the head's left top/bottom tiles and an authored 5x7 owner
digit into three contiguous 4bpp tiles (96 bytes). The fourth tile in the same
128-byte cache stores a validated ROM key. Class, appearance and owner form the
cache stamp; page movement within an owner reuses it. The old 64-byte footer
caption is no longer rendered; its context area is reused. ARM context usage is
480 bytes within the unchanged 512-byte character tail. No new persistent
allocation or Flash reads are introduced by the indicator.

A typed Thumb bridge replaces the native sprite-list walker entry at
`08008B18`, replays the complete native walk, then appends the indicator. It
requires bank mode 4, grid/page states 13/14, no detail/amount overlay, native
1D OBJ mapping and the expected VRAM base. Two OAM entries, three tile slots
and two possible copy-queue entries must remain; otherwise drawing is skipped.
Only OAM attributes 0–2 are changed, preserving affine matrix storage.

Two independent native registries share physical palette banks 4–6. Acquire
uses object `0802844D` and enemy `08016845` typed Thumb shims; both must grant
the same bank. Mismatch or exhaustion releases every acquired reference and
refuses drawing. Cache reuse and release validate both registry identities,
selectors and counts, avoiding stale-scene ownership. Successful owner change,
bank close, load/reset and character replacement release the corresponding
references. A frame scan additionally refuses any existing generic UI object
using that bank or an 8bpp object that could use its colors. No bank is owned
merely because one screenshot did not use it.

Palette colors are copied into the native palette shadow before its own DMA.
Tile sources remain character-owned until VBlank consumes the copy queue.
Before repurposing the cache for another owner, the renderer checks pending
source intervals in the native queue; it leaves a still-queued cache unchanged.
There are no per-frame resource preparations, palette reference increments or
heap allocations while an unchanged owner is displayed. The WBR2 RAM marker
rejects the previous context shape; this is an emulator-state boundary only,
not a change to the 64 KiB battery format.

`tests/test_warehouse_avatar_draw.py` executes the actual frame C with bounded
service mocks, including maximum valid OAM/tile/copy budgets, malformed owner
metadata, palette collisions, pending-source/cache reuse, source packing and
unchanged OAM attribute 3. Storage tests separately cover joint-registry
refcounts, mismatched handles, exhaustion and scene reassignment.

## Historical revision 08 acceptance

Final ROM: `3c264e38053a03b89a3cb5ec6a785e4b35e54df79dbafdbf4037b49eade9795f`.
Two builds reproduced ROM, payload and BPS bytes exactly. The selected
Warrior/Magic-user portraits and numbers 1/2 were inspected on native frames;
page capacities 1–5 and bank-held ownership were checked on the same candidate.
The complete fresh-cold route performed real native button deposits/withdrawals
and ordinary save, followed by both-role fresh-core battery-only reloads.
Its controlled NPC entry and capacity-fixture boundaries are recorded in the
[fixture manifest](../tests/fixtures/warehouse-browser/manifest.json).

The paired full-frame comparison changed 116 pixels, all within `(166..173,
60..75)` or `(166..173,80..87)`; inventory cells, descriptions and rendered
colors outside these rectangles were identical. These are emulator/runtime
results for two test characters, not a claim of all 144 appearances being
visually accepted in gameplay or of physical cartridge/multiplayer acceptance.
The [three authorized warehouse screenshots](screenshots/manifest.json) are
copied into the source project; font atlases, raw sprite/palette resources, captures of
failed experiments and diagnostic memories stay external.

## Revision 09: two-pixel left shift

ROM `f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4`
moves both indicators left by two pixels. Exactly one ROM byte differs from
08: offset `01001A0C`, immediate `A6` to `A4`; the compiler shares that X value
for both objects. No other game byte, cache/layout or save logic changed.

The fresh-cold transfer/save route and both-role battery-only reload repeated
successfully. Owner A/B and five-page screenshots were inspected. All 116
changed pixels relative to the indicator-free control fit the new rectangles
`x164..171,y60..75` and `x164..171,y80..87`; no old-position residue remains at
x172..173. Original indicator pixels shifted left by two match exactly.
The input/output battery bytes remain identical to the accepted 08 results.
