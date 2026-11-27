# Character warehouse browser: native UI analysis

This investigation targets a browser over existing character-owned warehouses.
It does not use the abandoned canonical shared snapshot format. The existing
64 KiB battery layout and each character's personal progress remain unchanged.
All addresses below were checked against the pinned fixed Simplified Chinese
ROM; EU source names are navigation aids only.

## Native ownership and staging

The native warehouse already stages its inventory in the item-menu manager.
There is no need to replace the current-character pointer at `03003580`.
The manager pointer is `03006500`.

| Field or routine | JP binding | Meaning |
| --- | --- | --- |
| Item collection menu task | `08082E44` | Native task; EU guide `08082BB0` |
| Manager mode | `+00` | Warehouse is 4 |
| Cursor / previous | `+04/+08` | Grid cursor 0–14 |
| State | `+18` | Warehouse grid 13; page sidebar 14; page purchase 15; money split 20 |
| Held source / index | `+1C/+20` | 22 means empty hand; 13 means warehouse source |
| Page / unlocked count | `+44/+48` | Zero-based page; 1–5 pages |
| Current item pointer | `+F0` | Recomputed from visible cache |
| Held record | `+F4` | Native 16-byte record |
| Warehouse cache | `+104..+5B3` | 75 native 16-byte records |
| Native remove location | `0807C4DC` | Location 13 clears cache item kind |
| Native place location | `0807C604` | Location 13 copies record into cache |
| Initial warehouse staging | call `08083348` to `08085430` | Active character stash to manager cache |
| Initial page count | `0808316C..08083176` | Character `+72` to manager `+48` |
| Native R page cycle | `0808051C..08080554` | Pressed `0100`; excludes money-split/detail |
| Native exit copyback | `080838A8..080838EC` | Manager cache to active character `+2E8` |

Grid state 13 uses `index = cursor + page * 15`. Geometry is three columns and
five rows, at screen `(184 + column*16, 32 + row*16)`. All native icon drawing,
current-item resolution, ordinary swaps, and split-currency operations use the
manager cache. The cache is therefore a suitable selected-owner window.

## Proposed browser boundary

A separately owned persistent context holds each valid created character's
warehouse records, unlocked page count, and native name bytes. The context must
outlive menu manager destruction until dirty foreign banks are saved. Builder
ownership covers allocation, slot validation, persistence and writeback.

On owner change: flush current manager records into that owner's context, load
the target owner's records into the same manager cache, set page/count and
invalidate cursor/detail refresh state. Only checksum-valid created characters
with 1–5 pages are enumerated. Flattened L/R traversal can enumerate owner/page
pairs while retaining the native 15-item grid.

An important native constraint is held-item ownership: picking up a warehouse
item does not remove its source until the eventual placement. `heldIdx` is a
stock index, and split-money code also accesses stock directly without calling
the generic remove helper. Switching owner with `heldFrom == 13` would make
those accesses target the wrong bank. The conservative initial policy blocks
owner changes until the held record is put down or canceled; native page
movement within an owner remains safe. Bag-held deposit can be supported later
with an explicit policy. Never treat a held copy as detached ownership.

On close, native cancellation/held-item handling must run before the selected
window is flushed. Then restore the active owner's own cache to manager storage
before allowing the original exit copyback. This preserves active personal
fields and prevents a foreign bank being copied into the current character.

## Native page-background dependency

The outer task chooses a page-background resource based on character `+72`,
even though it detects changes using manager `+44/+48`. This can be redirected
to the selected manager count without modifying any character field:

- Address `080835FA`, expected eight bytes `0748006872300088`.
- At this point `r1` is the manager, loaded at `080835E4` and unchanged.
- Proposed bytes `886CC046C046C046`: `ldr r0,[r1,#72]` followed by three NOPs.
- The subsequent subtract-one/table dispatch and resource loader remain native.

The following resource bases encode unlocked counts 1–5:
`4000001B`, `4000001C`, `4000001E`, `40000021`, `40000025`, plus selected page.
The load occurs at `08083662` via `0800B2DC`.

Page purchases also need ownership handling. Native state 15 mutates the active
character's page count, so foreign purchases must be disabled or separately
redirected; merely showing foreign pages through manager `+48` does not make
that mutation safe. The browser request needs only already-unlocked pages.
A temporary overlay of the active character's page-count field is avoidable
with the background read patch and would add save/interruption hazards.

## Presentation and outstanding checks

The native name printer at `08019F30` accepts a pointer to 16-bit native
glyph codes plus tile X and Y. It stops at `FFFD` (literal `0801A0B0`) or a
code with bit 15 set. Actual Alex codes are `00B1/00DC/00D5/00E8/FFFD`.
Use bounded native name bytes from the persistent owner context and ensure a
terminator; never pass arbitrary raw bytes as ASCII. It reuses native glyph
resources and the existing rendering queue. No font or tile assets should be
copied into source. These observations guided historical candidate 05.
The current avatar revision preserves the native stat/item description line
and existing active-character gold display.

The preceding section records the original investigation. Implemented policy
and exact-candidate runtime evidence follow below; host layout checks alone
do not establish battery persistence or native gameplay acceptance.

## Historical candidate 05 UI policy

`warehouse_browser_ui.c` uses the storage service API rather than owning a second
cache. L/R enumerates each owner's unlocked pages and probes another slot only
at an owner boundary; failed selection leaves the displayed bank intact. A bank
held-source (13) wraps only within its own pages. A bag-held source (0) may
change owners. Navigation consumes simultaneous A/B and working D-pad repeat
bits, requiring a fresh confirmation after switching a target cache. The raw
native debounce source is never written.

Foreign A actions in the grid, or actions whose held source is the foreign
bank, first reserve the lazy dirty cache. Allocation failure consumes A before
native ownership changes. Foreign page purchases are blocked because their
original native write targets active-character progress; current-owner page
purchases remain native.

The name/page toast uses the context-owned 32-halfword caption and UI timer.
It appears for 60 frames on initial entry or L/R navigation, and while an empty
bank cell is highlighted. D-pad/A/B clears the toast immediately; an occupied
cell's native item description resumes after expiry. Drawing is restricted to
states 13/14 without detail/amount overlays, after the original description
pass. The format is owner slot number, bounded native name, and current/max
page. At most 14 glyphs fit the footer at tile `(1,18)`; only its two map rows
are cleared. No portrait or stat area is covered.

The checked SC runtime font bank pointers at `03005D60` have seven valid banks
followed by zero pointers. Caption names terminate at `FFFD`, bit-15 controls,
zero, eight glyphs, or codes above `0700`, preventing a malformed saved name
from indexing beyond those native banks. Latin name codes were checked from
actual Alex save data. The initial ASCII-offset inference was disproved by candidate 04's actual
caption screenshot. Reading the pinned SC font bank established digits 0–9 at
`00EF..00F8`, blank at `00FF` (the only all-zero glyph in bank 0), and slash at
`00A2`. The UI now uses those verified codes; exact-candidate screenshot
acceptance must accompany the corrected build. External font atlases remain
outside Git; the source contains only native code metadata.

Additional native hooks:

| Site | Expected bytes | Bridge and continuation |
| --- | --- | --- |
| `08083348` | `02F072F81AE00000` | Open: original staging copy, storage open, timer; resume `08083385` |
| `080838A8` | `114A106872300088` | Close: storage flush/restore, replay native copyback setup; resume `080838B1` |
| `080836F8` | `7CF77AFE094D2868` | Draw: toast after native description, original Yield, replay two loads; resume `08083701` |

All C boundaries align SP to eight bytes and restore its exact native value.
Native imports are real Thumb symbols ending in explicit BX shims. The browser
input bridge is standalone by default; optional gear calls require an explicit
`WAREHOUSE_BROWSER_WITH_GEAR` define. Existing gear source files are untouched.

`tests/test_warehouse_browser_ui.py` compiles and runs the actual UI C against
isolated native-layout storage bindings. It checks owner/page routing, invalid
owner skipping, source ownership, simultaneous navigation/confirmation,
allocation refusal, foreign purchase refusal, overlay suppression, bounded
caption content, footer-only writes, cancellation and native-description
restoration. These checks do not substitute for native UI or battery cold-load
validation.

Candidate 05 (`1bd3e33939d7c1d6df653cb3f88dbd531ef693d355ad746b90e91de61550e364`)
completed the state-free native bank route and displayed `2 Pam 1/2` correctly.
The accepted screenshot was taken 17 frames after switching to allow the native
deferred glyph upload to finish; an earlier five-frame capture still showed
the previous item description and was rejected as caption evidence. Actual
button deposits/withdrawals and ordinary save were followed by both-role
fresh-core battery-only reloads; see the fixture manifest.

## Avatar revision 08

The footer toast and its `080836F8` draw hook have been removed. The selected
owner is identified by a cropped half-face and small number in the narrow
passage between the two inventories; native page/sidebar, descriptions and
attributes retain their areas. See [resource, palette and frame ownership](warehouse-avatar.md).
The sidebar numbers remain pages of the selected owner, not character slots.
