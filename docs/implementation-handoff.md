# Implementation handoff

The combined profile now includes health bars, two accessories, Soul forging,
personal-bank browsing and optional title Info. Accepted combined ROM SHA-256:
`c4337dae9107b3f7d2ee229494df42cca138b84c1a7ed0ef4d20f92fd6197512`.
Build it directly from the repaired SC baseline; do not stack legacy patches.
GEAR05 and warehouse09 remain separate reference profiles with unchanged ROM
hashes. Exact evidence boundaries are in [testing](emulator-testing.md), baseline
changes in [ROM structure](rom-structure.md), and controls/build options in
[title Info](title-info-analysis.md).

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

In the combined profile, allocation literal `0801356C` grows `CAC→CB4`:
only an eight-byte signature/pointer tail remains with the character. The ARM
480-byte browser context is allocated on demand; native SAV payload stays
`CAC`. Heap ownership/span guards reject old emulator-state allocations.
`WAREHOUSE_BROWSER_LAZY_CONTEXT` selects this path; the standalone warehouse09
retains its original 512-byte inline tail and byte-identical accepted ROM.

A foreign dirty array costs 1,200 bytes, reserved before mutation. Allocation
failure refuses that action. Select/Save now use one 4,096-byte scratch buffer;
Load uses `4096 + 0x520 = 5408` bytes. On low-memory Load, C frees scratch and
returns busy=2; its bridge yields and retries without retaining workspace.
Seven dirty banks request 8,400 bytes, plus context/scratch, allocator headers
and unrelated game allocations. These are service budgets, not whole-game peaks.
There is no per-frame Flash polling or permanent array for every owner.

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
owned browser context. Two native palette registries (`0802844D` and `08016845`) must both lease
the same bank 4..6; mismatch, collision or budget exhaustion skips drawing.
Owner change/close/reset releases references. Pending source checks prevent
cache reuse before queued copies finish. No extra avatar allocation is used.

## Combined scheduling and lifetime

`WarehouseBrowserInputBridge` owns the sole `0807CA00` hook: accessory/forge/bank
preflight, native input once, then postprocessing. `CombinedFrameBridge` owns
`08008B18`: native walker once, idle collector, health bars, avatar and optional
Info. Build defines enable the combined services without changing legacy paths.

Clean bank close releases palette leases and marks the context collectible;
the frame collector frees it only after all queued DMA source intervals drain.
Dirty foreign buffers remain until verified normal Save, or explicit character
load/reset discards pending RAM. Save pins the context across yielding native
calls. Reset stops rendering, pins destruction and clears ownership before free,
preventing collector races/double free. A queue still owning a cache is a refusal
case, never permission to reuse/free that memory early.

Use the exact combined ROM for equipment, bank transfers, forging, native Save
and both-role fresh-core battery reload. Keep failures distinct: malformed owner
or failed allocation refuses mutation; a foreign verification failure is not
promised recoverable by retry. [Testing](emulator-testing.md) separates these
routes, host failure cases and hardware limits. Info uses an additional eight
bytes in the title allocation, independent of character/browser ownership.

## Native difficulty and hidden-class research

Bindings below use the original repaired SC hash in [ROM structure](rom-structure.md),
not inferred EU addresses. These are native behavior findings, not new patches.

| Subject | Verified address / interpretation |
| --- | --- |
| Advanced session mode | `03003518` bit `200`; set/clear/query `0800C758/C76C/C780` |
| Enemy bank selection | Spawn `08015EDC..08015EE4` adds 197 to the species index in Advanced; definitions `08440B58`, stride `24C`, pointer at actor `+450` |
| HP initialization | `08017CE4..08017D00`: three times scaled signed definition `+17A`, stored at actor `+5C/+1D6`; single-player rate is 100% |
| Saved mode carrier | Associated `+2C` bit `200` becomes summary `+7` if word 0 is 3/4; `08002D8A` clears it when resume position `+1E=FFFF`; `0807ADAA` restores accepted mode |
| Separate progress | Normal associated `+4/+8`, Advanced `+C/+10`; save `0806549A..080654CE` copies the matching scene pair |
| Hidden-class predicate | `0807ABFC` checks eight valid paired saves; associated `+4` bit `1000` in any owner enables the creation gate |
| Creation gate | `080036F4` second task argument, live SP `+490`; `08003BD4..08003BE2` changes navigation target 6 to raw class 8 |
| Native progress writer | `080590A0(level)` ORs `1<<(level-1)` into scene `+74` (Normal) or `+7C` (Advanced); Normal index 13 feeds the hidden-class bit through native save copyback |

Reproduce difficulty by stopping at `08015EDC` in the same native opening
snapshot: both branches use controlled species register r5=0, preserving other
flags while toggling `03003518` bit `200`; continue to `08017D20`. Native
Normal/Advanced select definitions 0/197 and produce HP 30/360. This proves
alternate definitions, not a global multiplier or natural Advanced unlock.
Counterexample: tutorial definitions 196/393 both yield 60 HP; that encounter
alone cannot establish that the difficulty flag has no effect.

Player-count table `08494FFC` has 12-byte records. Controlled native count 1..4
yields HP 60/108/144/180 and attack base 8/13/14/15. Record `+0` scales HP;
`+4` adjusts definition `+174` through actor `+378` into attack `+1CC`
(`0801C574..0801C584`), consumed by damage code `0801EBAA..0801EBD4`.
The third word has no identified consumer; do not call it XP or gold.
Overriding a native count return is not real multiplayer acceptance.

Old-format battery cold tests reach `0807ADCE` through native Continue: valid
word0=3/4, `+2C bit200` and controlled `+1E=0` restore Advanced; word0=2,
invalid checksum, or `+1E=FFFF` do not. No invented level was entered. Native
snapshot writers `08062798/080628CE` copy `03003518 & FFFFFEFF` into associated
`+2C`, retaining bit9. These tests establish resume guards, not natural unlock.

Reproduce the hidden gate using copies of the original two-role battery:
set slot 0 associated sector 8 `+4` bit `1000`, recompute complemented-byte-sum
at `+51C`, then cold-boot the native ROM and enter character creation. Gate=1
and native Left navigation selects raw class 8. The same flag with invalid
checksum yields gate=0 and class 6. Only file offsets `8005/851C` change;
the original battery remains untouched. This is a controlled save experiment,
not a naturally played unlock. The progress writer/callers support a Normal
index-13 completion flag; its named area/boss and natural route remain unverified.
Normalizer `0801DC54` maps 8 to 6 for some consumers, which does not establish
complete class equivalence. No persistent RAM or save layout is added.
