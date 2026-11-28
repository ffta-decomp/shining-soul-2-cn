# Implementation handoff

GEAR05 and warehouse09 are **separate patches of the repaired Simplified Chinese
baseline**. Do not stack them. A combined patch remains a proposal awaiting
review; it has no combined-runtime acceptance. Exact hashes and test limits are
in [emulator testing](emulator-testing.md); base changes are in
[ROM structure](rom-structure.md).

## Native interfaces shared by the implementations

Addresses below are actual JP-derived SC bindings, not EU source addresses.
Typed Thumb imports use an odd target and `BX`; bridges preserve overwritten
instructions, native registers and exact SP, aligning SP to eight bytes for C.

| Binding | Address / layout |
| --- | --- |
| Active character / menu manager pointers | `03003580` / `03006500` |
| Item record | 16 bytes: u16 kind/id/modifier at `+0/+2/+4`; u8 enhancement/grade/status/active at `+6/+7/+8/+9` |
| Newly pressed / held / directional repeat | `030013C4` / `030013AC` / `030013A8` |
| Repeat timer, not a key buffer | `030013C0` |
| Shared menu input | `0807CA00` |
| Native sprite walk / frame-tail hook | `08008B18` |
| Shadow OAM / count / tile cursor / OBJ base | `030013D0` / `03002954` / `03002958` / `0300295C` |
| QueueCopy / queue count | `08001348` / `030023F8`, capacity 400 |

QueueCopy ultimately uses CpuSet32: copy sizes must be multiples of four.
A six-byte request copies only four bytes. Sources must stay alive until the
native VBlank queue consumes them. OAM appenders preserve attribute 3, which
shares affine-matrix storage, and refuse exhausted OAM/tile/queue budgets.

## GEAR: health bars, second accessory and Soul forging

Health bars read five enemy slots of stride `454` hex: pool pointer
`030057B4`, active mask `030057BC`, current/max HP `+5C/+1D6`, team `+1DC`,
Q8 coordinates `+14/+18`. The renderer checks positive HP, enemy team and native
visibility/death state; active-mask membership alone outlives death briefly.
`0800B570` projects world coordinates. Menu/scene gates suppress hidden actors.
The original native walk runs before patch OAM submission.

The old Soul equipment record at character `+138` becomes a second accessory;
the original accessory remains at `+148`. New placement accepts kind 6, ID <96.
Existing kind-7 Souls remain intact, inert and removable to the bag. No SAV
field is added. Derived activation bytes/charge and the unsafe Soul-ID HUD
lookup are disabled; the static SOUL gauge is cleared only on its exact native
BG0 signature, leaving HP/SP cells unchanged.

At `0801B81A` the original Soul stat path is skipped. At `0801BB00` the bridge
applies the original ring and second ring exactly once through `0801AE64`,
before native caps/derived calculations. Ring definitions are
`083A3084 + id*18C`, properties at `+178`. Slot-5/6 previews replace the
appropriate ring while retaining the other. Additive effects were traced for
rings 40/41; this is not exhaustive acceptance of every special-effect pair.

Artwork uses native ACC tiles, not extracted assets. With BG2 control `9A01`,
copy three eight-byte rows `0600D2C0→0600D1C0`, `D300→D200`, `D340→D240`.
These are tile rectangles `(0,11)→(0,7)`, width 4, height 3. Authenticate every
source/destination row and reserve up to three queue entries (count <=397).
After native rendering, scan pending map writes and reappend affected rows
when a native reload would overwrite them. Modes 2/3/4/6 share this equipment
panel; mode 5 does not. Item/cursor x anchors change 12→16 at `08081546`,
`08081570`, `080806BE`; ownership and vertical placement stay native.

Soul-forging policy in `engine/soul_forge.c`:

```text
first = valid kind-2 weapon (ID <747, status 0)
middle = empty; third = valid kind-7 Soul (ID <40)
held item and currency input = empty
level = definition[083E664C + SoulID*188 + 17C] & 15
require level 1..5, metadata upper part <=7
require current enhancement 0..20 and current + level <=20
confirm and animate through native UI; revalidate the live recipe
change weapon byte +6 only; nativeRemove(location16, index2) consumes Soul
```

The 21-entry native enhancement scale starts at `084C002C`; `084C0080` begins
the next table. Thus byte width is not permission to allow +255. Overflow,
wrong slots or invalid metadata refuse without consuming items. No extra gold,
forge accumulator, Soul skill, RNG roll or success chance is added. Native
three-ore forging remains a separate path. Manager tray records are
`+104/+114/+124`, held `+F4`, currency `+134`, state `+18`, flags `+28`.
States 16/18/19 are tray/confirmation/animation; patch flags `20000000` and
`40000000` hold the admission latch and pending recipe. Cancellation clears
pending state; double confirmation cannot consume another Soul. Commit is an
uninterrupted RAM transaction, not a claim of power-loss-safe Flash writes.
GEAR also restores the repair's forge Up mask at ROM `7FF84`: `20→40`.

## Warehouse: browse existing personal banks

`engine/warehouse_browser.c` retains the original 64 KiB SAV. Owner n uses
4 KiB sectors n and n+8; payloads `CAC` and `51C`, each followed by its native
complemented-byte-sum checksum. Bank items occupy primary `+2E8..+797`
(75×16 bytes), pages at `+72` (1..5). Manager `+104` already stages all items;
`+44/+48` are page/page count. Native location 13 accesses this staging window.
The global character pointer and inactive personal progress are never swapped.

L/R traverses created owners and their unlocked pages. A bank-held item
(source 13) cannot cross owners; a bag-held item (source 0) can be deposited.
Invalid/uncreated owners are skipped. Foreign capacity purchases are blocked;
the active owner's native purchase path remains. Simultaneous navigation and
A/B/direction input is consumed so an old-owner action cannot hit the new bank.

Character allocation grows `CAC→EAC` through literal `0801356C` (load at
`08013230`, reset/free path `08013214`). A 512-byte owned tail holds the current
480-byte context. Native SAV payload length stays `CAC`. Before touching the
tail, heap-span/ownership guards reject old `CAC` emulator-state allocations.
Foreign dirty arrays are allocated lazily, 1,200 bytes per edited owner, before
mutation; allocation failure refuses that action. Browsing uses no persistent
item copy and no per-frame Flash reads. Validation/save uses two temporary
4 KiB buffers; seven dirty owners plus scratch request at most 16,592 bytes,
plus the 512-byte tail, native allocator overhead and other game allocations.
This is a service bound, not a measured whole-game peak.

Open/close hooks `08083348` / `080838A8` load selection and flush it after native
held-item handling. Close restores the active bank before native copy-back.
`080835FA` reads selected manager page count instead of active-character pages.
Dirty foreign caches outlive the menu, but are freed on verified save or
character load/reset/discard. Save preflights native checksums and owner
fingerprints before writing: only foreign bank/pages/checksum change;
associated sectors and unrelated primary bytes are preserved.

Multi-sector save is not power-loss atomic. Verification failure is reported;
a foreign write followed by failed verification can leave a fingerprint conflict
on retry. Preserve the original SAV; automatic recovery is not promised.

The indicator uses native class/color at primary `+10/+12`; classes 0..8 and
16 palette variants. `WarehouseAvatarPrepare` validates resources through
`08006D99`; class descriptors start at `0843EF5C`, stride `58`. No font/atlas
asset is embedded. Native 32×32 sprites provide the cropped head; only its left
8×16 is shown at `(164,60)`, owner digit at `(164,80)`. Native page buttons
still mean pages 1..5. The 128-byte tile cache and 32-byte palette stay in the
tail. Two native palette registries (`0802844D` and `08016845`) must both lease
the same bank 4..6; mismatch, collision or budget exhaustion skips drawing.
Owner change/close/reset releases references. Pending source checks prevent
cache reuse before queued copies finish. No new persistent allocation is used.

## Combined-patch design awaiting review

Use one combined build from the authenticated original repair ROM, not a chain
of BPS files. Both current profiles replace `0807CA00` and `08008B18` and place
payload at `1000100`; their current byte-level outputs therefore conflict.
The existing `WAREHOUSE_BROWSER_WITH_GEAR` input chain is the integration point:

```text
input: accessory/forge/bank preflight -> native input once -> postprocessing
frame: native sprite walker once -> health bars -> bank owner indicator
close: release palette leases; defer clean-context free until queued copies finish
save: preflight all foreign owners -> native-format writes/verify -> free saved caches
```

The proposed merge would reduce the always-present character tail from 512 to
8 bytes and allocate the 480-byte ARM browser context only when needed. Clean
close would free it after every queued DMA source is consumed. Each dirty
foreign warehouse would retain its 1,200-byte buffer until ordinary Save
succeeds. Proposed scratch targets are one 4,096-byte buffer for Select/Save
and `4096 + 0x520 = 5408` bytes for Load. Reset must stop rendering and prevent
collector/double-free races. These are review targets, **not implemented memory
savings or accepted combined behavior**. Existing independent versions above
retain their actual 512-byte character tail and two-buffer paths.

Acceptance must use the same combined ROM for equipment, bank edits, forging,
ordinary saving and fresh-process loads of both characters. Measure free and
largest-contiguous heap before opening, after clean close, with dirty edits and
after Save; include allocation-failure refusal and queued-source lifetime cases.
