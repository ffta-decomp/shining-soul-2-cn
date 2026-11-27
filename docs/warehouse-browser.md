# Browse the eight personal warehouses in one SAV

Status: implemented and host-tested; avatar candidate 09 passed original-format
battery cold boot, native UI transfers, ordinary save and both-role battery-only
fresh-core reload. The superseded
canonical shared-warehouse experiment is preserved outside the repository;
its new-format restrictions do not apply to this browser.

Each character keeps its original personal warehouse. The bank interface can
select another existing character's warehouse and freely deposit or withdraw
items through the native controls. Uncreated or invalid character slots are
disabled. Existing native 64 KiB SAV files remain the input format. There is
no canonical merged copy, new Flash layout or external save editor.

## Actual native layout

Character `n`, from 0 through 7, owns primary sector `n` and associated sector
`n+8`; each sector is 4 KiB. Primary payload length is `0xCAC`, associated
payload length `0x51C`. Each payload is followed by one complemented byte-sum
checksum. Both must pass before a foreign warehouse is available.

The personal warehouse occupies primary-sector `+0x2E8..+0x797`: 75 complete
16-byte item records. Unlocked page count is the halfword at `+0x72`, with
15 records per page and maximum five pages. Original character data, all
personal progress and both native checksum conventions stay in place.

Native bank UI already stages all 75 records at manager `+0x104..+0x5B3`.
Manager `+0x44` is current page and `+0x48` is page count; location type 13
accesses that staging array. The selected bank stock index is
`cursor + current_page * 15`. Bag and equipment locations continue accessing
the active character. No global character-pointer substitution is needed.

## Pending RAM ownership

Foreign withdrawals change the active bag immediately, so saving foreign
warehouses on every owner switch would persist only one half of a transfer.
Keep pending foreign changes in owned RAM until the active character's normal
save. Closing the bank restores the active character's own warehouse and
page count; it does not silently write another character.

The native bank manager is freed at bank close and cannot own this pending
state for the rest of gameplay. The pending state is owned by a bounded
context appended to the native character allocation. JP `0x08013214` frees and
recreates that allocation on character selection; `0x08013230` loads its size
from the word at `0x0801356C` (`0xCAC` in the input, patched to `0xEAC`),
then allocates and stores the pointer at `0x03003580`. The new tail is explicitly
initialized after native initialization. Existing
native frees then release the whole allocation on title/character changes.
No unowned fixed RAM address, writable new global or orphan heap pointer is
introduced. The native saved/copied character payload remains exactly `0xCAC`.

The character allocation grows from `0xCAC` to `0xEAC`: a bounded **512-byte
inline context**, not eight permanently allocated warehouse arrays. The size
literal `0x0801356C` has one Thumb literal-load reference in the initializer,
at `0x08013230`; native save/load/copy payload lengths remain `0xCAC`.
The context holds selected/active owner, lazily discovered validity, names,
page counts, original primary/associated payload fingerprints, eight dirty
pointers, class/color metadata and the cropped-avatar cache. The current ARM
context uses 480 bytes within the same 512-byte allocation. It contains no
foreign items initially.

The native manager already owns the visible 1,200-byte stock array. A foreign
owner receives a separate 1,200-byte dirty allocation **before** a potentially
mutating native input is accepted. Allocation failure consumes that action
without changing ownership. Merely browsing creates no persistent item copy.
Dirty buffers are freed after their verified writes, on successful native
load, or before native character free/reinitialization, including NoSave/title
selection. Clearing a context never silently leaks those allocations.

An uncached owner switch validates its native primary/associated pair using
two 4 KiB temporary native heap buffers, then releases both. Invalid/uncreated
owners are remembered and skipped without repeated Flash reads. Valid cached
metadata is reused; a clean warehouse is re-read only on selection, not every
frame. UI readiness, names, pages and caption access never read Flash.
Save reuses the same two 4 KiB buffers for **all** owners. Host measurement with
one dirty foreign warehouse peaks at 8,192 bytes of scratch plus a 1,200-byte
pending buffer, in addition to the 512-byte character tail. These are requested
payload sizes: native heap block headers and allocator slack add overhead.
Each additional edited owner costs another 1,200-byte pending allocation
until saved/discarded; with all seven foreign owners dirty, requested scratch
and pending payloads can reach 16,592 bytes. The native UI allocations are
separate. This is a bound for these services, not a measured whole-game peak. There are no sector arrays on a task stack.

## Implemented flow

```text
open bank:
    use active character RAM for its own warehouse, including unsaved changes
    discover other owners lazily on attempted selection using both checksums
    retain dirty cached foreign edits on repeated bank opening
    start selection on active character's own warehouse

switch owner:
    require empty hand/source22, or an active-bag-held item/source0
    block a bank-held item/source13 from changing its original owner
    flush native manager stock into current own RAM or existing foreign dirty buffer
    choose only another valid owner; uncreated slots cannot be selected
    load chosen warehouse from dirty buffer or on-demand Flash into native manager
    refresh selected page count and display without reading Flash per frame
    disable foreign page-purchase confirmation; existing unlocked pages stay usable
    leave active bag, equipment and global character pointer unchanged

close bank:
    finish native held-item return/cancel handling
    flush selected owner into its cached warehouse
    restore active owner's warehouse/pages before native copy-back/save
    retain foreign dirty arrays in character-owned RAM

ordinary save:
    restore/validate active owner's own warehouse first
    preflight every dirty foreign owner before any Flash write:
        both original native checksums still valid
        cached original owner fingerprints still match
        page bounds and sector indices valid
    prepare active primary/associated sectors and native checksums
    preserve repaired ground-item copy; program/verify the active pair
    for each dirty foreign owner:
        read its entire primary sector into owned scratch
        replace only its warehouse bytes, page count and native checksum
        program and verify that primary sector
        update its original fingerprint and free its dirty allocation only after verification
    propagate failure; keep unverified pending arrays for diagnosis

NoSave/title/character replacement:
    discard pending cache with the original character allocation
    do not write inactive characters merely to clean up RAM
```

A foreign write must preserve every primary-sector byte outside warehouse,
page count and checksum; its associated sector is never rewritten. Identity
fingerprints prevent pending edits being applied to a deleted/replaced owner.
An active newly created, unsaved character may access its own live warehouse;
other uncreated slots remain disabled.

The save remains a sequence of physical sector writes. Complete preflight
prevents known stale-owner writes, but does not make several sectors atomic
against power loss. Saving the active bag before foreign owners favors item
preservation; interruption can retain an older source copy. Hardware atomicity
is not claimed. Native write/verify failure is returned as failure. Pending
buffers remain available for diagnosis, but automatic recovery/retry is not
guaranteed. In particular, if a foreign sector was programmed successfully
but verification fails, its cached original CRC remains unchanged. A later
save can refuse that owner's changed Flash contents as a fingerprint conflict.
Recovery then requires the preserved original battery backup or explicit
manual investigation; the browser does not silently accept or overwrite that
ambiguous state. Earlier owners whose writes were verified have already had
their fingerprints updated and their buffers freed.

The host retry test covers failure of the active character's first-sector
verification before any foreign write. It does not establish successful retry
when a foreign sector was already written and then failed verification.

## Native UI integration

The background page-count reload at JP `0x080835FA` reads the active
character's `+0x72`. Its input `r1` still points to the manager; the patch substitutes
`ldr r0,[r1,#0x48]` to use the selected owner's page count without overlaying the
active character. Initial bank copy is called at `0x08083348`; final bank
copy-back spans `0x080838A8..0x080838EC`. Its bridge flushes the selected
owner and restores active stock before the original copy. The input bridge at
`0x0807CA00` handles L/R page/owner navigation and allocation preflight; the
post-draw bridge at `0x080836F8` displays a 60-frame owner/page caption.
Simultaneous L/R and A/B/direction input is consumed on a page change so an
action checked for the previous owner cannot mutate the newly selected bank.

Native page purchase remains available for the active owner's warehouse.
Foreign page-purchase confirmation (state 15) is blocked in the initial
browser; all already unlocked foreign pages remain freely accessible. This
avoids mutating another owner's capacity or assigning its purchase cost to
the active character. No pages are automatically granted.

The standalone profile `config/profiles/pgcg-suni007-sc-warehouse-browser.json`
pins exact original hook bytes and the complete input ROM hash. It includes
only browser storage/UI sources. Ordinary inventory, shops, forging, own-bank
page purchases and saves without pending foreign changes retain their native
paths; runtime regression evidence is required separately from compilation.

Host tests use independent old-format two-character Flash fixtures,
assert full unrelated-sector and unrelated-byte preservation, reject ghost
owners/stale identities, and cover repeated open/close, allocation/verification
failure, lazy-read counts and cache discard. They check native checksums and
complete unrelated sector contents independently of the C implementation.
UI policy tests exercise the actual C input/refresh/caption service. Emulator
acceptance must perform actual native bank deposits/withdrawals followed by ordinary save and cold load of both
characters using the exact candidate ROM and the same battery file throughout.

Original-format battery SAV compatibility does not imply compatibility with
baseline emulator memory snapshots (`.ss1`). The character heap allocation is
larger in this patch. Before touching the context, runtime verifies the native
16-byte heap header's allocated bit, next-header bounds, reciprocal physical
link and available payload of at least `0xEAC`. An older `0xCAC` allocation
cannot be treated as owned context. Start a fresh emulator process with the
original battery file; take later snapshots only from the candidate itself.

For read-only runtime memory measurements, native heap free-list sentinel is
`0x03002410`. Follow its `+0x0C` link and each free block's `+0x0C` until the
sentinel. A block's raw span is `*(block+4)-block`; allocatable payload is
span minus its 16-byte header. Native `0x080016C8` returns largest raw span;
`0x080016EC` sums raw spans. Captures before/after bank open, first mutation,
close and save should report both free payload and largest allocatable block.
These measurements require no per-frame Flash polling or new engine buffers.

`tools/inspect_heap.py` reads only explicit complete EWRAM/IWRAM captures and
validates free-list links, bounds and the character allocation. Ten independent
synthetic tests cover normal/empty lists, cycles, broken reciprocal links,
allocated free blocks, invalid extents, unaligned/out-of-RAM pointers and
incomplete captures.

A baseline forge capture contains an odd trailing free boundary `0x0203FF01`.
Native allocation/largest-span code subtracts that field unchanged. The tool
therefore retains its raw span and emits an explicit anomaly; it does not mask
the address or claim the physical heap is clean. In that baseline snapshot
it reports 53,125 raw payload-span bytes, a largest raw payload span of 52,613
bytes and a largest four-byte-aligned request of 52,612 bytes. These are
measurements of that baseline capture, not browser acceptance or a continuous
peak. The character block is independently reciprocal/aligned and `0xCAC`
bytes there, as expected before the browser allocation extension.

## Accepted candidate 05

ROM SHA-256: `1bd3e33939d7c1d6df653cb3f88dbd531ef693d355ad746b90e91de61550e364`.
The [fixture manifest](../tests/fixtures/warehouse-browser/manifest.json) pins
the original two-role battery and result. A native-bank NPC callback/position
setup was explicitly controlled after a fresh battery boot; all bank transfers
and saving used native button inputs. No baseline or candidate RAM snapshot
was loaded in the accepted final route.

A deposited food from its bag into B's warehouse and withdrew B's herb into
its own bag. After native save, two new emulator processes loaded each role
from the same result battery, without state or RAM edits. Their items and
respective one/two-page capacities were correct. B's unrelated primary bytes,
its associated sector and every unrelated sector stayed byte-identical.
Uncreated owners were skipped. Merely closing the dirty bank without saving
left the exported battery identical to the input; a new-process restart
discarded pending changes. This is not an in-game NoSave-menu acceptance claim.

Measured visible-bank free payload was 49,740 bytes; the first foreign mutation
reduced it to 48,524, exactly 1,200 payload plus a 16-byte native heap header.
Character allocation was `0xEAC` (3,756 bytes). These are snapshots, not a
whole-game peak claim; see the inspector's raw-boundary anomaly notes above.
The native sidebar numbers are the selected owner's pages, not character
slots. The footer `2 Pam 1/2` means character 2 Pam, page 1 of 2 unlocked pages.
Gray alone does not distinguish an unselected page from a locked one.

## Accepted avatar revision 08

The latest ROM is
`3c264e38053a03b89a3cb5ec6a785e4b35e54df79dbafdbf4037b49eade9795f`.
It replaces the historical 05 footer caption with a half-face and owner number
in the passage between inventories. Native page selection remains unchanged;
all five pages fit alongside the indicator. See [the resource and ownership
audit](warehouse-avatar.md) and [actual screenshots](screenshots/README.md).

The exact candidate repeated the full fresh battery boot, controlled complete
native-bank entry, actual button transfers, ordinary native save and separate
fresh-core battery-only reloads of both roles. The output battery is identical
to the accepted earlier result: `6436e5db9efcaa64398723d89287f765557ad53bce782d7c9b749e3dc343c985`.
Foreign bytes outside warehouse/checksum and unrelated sectors remain
identical. Five-page and held-bank-item branches use only this candidate's
own fresh-cold states and matching battery, not old-version memory snapshots.
Pixel comparison found 116 changed pixels, all inside the 8x16 head and 8x8
number rectangles; all other rendered pixels match the paired layout control.
The host tests cover OAM/copy/tile limits, palette collision, dual-registry
lease refcounts and pending-source safety separately from these runtime checks.

The screenshots in `docs/screenshots/manifest.json` are the owner's explicitly
requested README illustrations. They are the sole curated-capture exception;
source ROMs, extracted graphics/font atlases and all diagnostic RAM/state
artifacts remain outside Git.

Revision 09 moves the portrait and owner number two pixels left, with no other
ROM changes apart from that shared coordinate immediate. Its fresh-cold
transfer/save and both-role battery-only reload repeated successfully; see
[the position record](warehouse-avatar.md#revision-09-two-pixel-left-shift).
