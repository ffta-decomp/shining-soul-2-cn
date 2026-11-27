# Repair edition: resource rewrite and save-hook context

This note supplements the complete binary-difference inventory in
`repair-edition-diff.md`. It describes the original PGCG simplified ROM and the
PGCG+suni007 simplified repair ROM supplied by the owner. No extracted game
text, glyph data or binary fragments are included in this source document.

## Scope and exact inputs

| Input | Size | SHA-256 |
| --- | ---: | --- |
| Original PGCG simplified | 16 MiB | `8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9` |
| PGCG+suni007 repaired simplified | 32 MiB | `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` |

There are 95,360 changed bytes in the common first 16 MiB: 14 bytes in five
small code/literal sites, and 95,346 bytes in the resource interval whose
changed-byte bounds are `[0x368938, 0x38E933)`. The second 16 MiB holds two
small repair fragments followed by zero fill. These are separate phenomena;
the expanded file size is not evidence that 16 MiB of new engine code was added.

## Why 95,346 changed resource bytes does not mean a wholesale rewrite

The pointer run beginning at ROM `0x391260` contains 1,493 monotonically
increasing valid pointers. Adjacent target boundaries define the examined
records starting at `0x368574`; the last examined record ends before the
pointer table at `0x391260`. Comparing those fixed boundaries gives:

- 952 records are byte-identical.
- 541 records differ.
- The pointer run itself remains unchanged, and the resource records keep
  their original allocated ranges.

The large byte-difference count is amplified by **in-record compaction**.
Deleting an early halfword shifts the following content, so a bytewise diff
counts many later positions even when their ordered glyph values survive.
For one small verified record, removing an internal timing control preserves
the following word sequence and adds filler near its end. That is evidence of
compaction, rather than evidence of a new translation for every changed byte.

Aligned halfword counts across `[0x368574, 0x391260)` are:

| Value | Original | Repair | Interpretation established below |
| --- | ---: | ---: | --- |
| `0xFFF8` | 7,248 | 829 | Text speed parameter becomes 1 |
| `0xFFF0` | 1,459 | 1 | Meaning not assigned |
| `0xFFFA` | 646 | 22 | Text speed parameter becomes 10 |
| `0xFFFF` | 3,532 | 15,761 | Native line-control value; also abundant in rewritten unused tails |
| `0xFFFD` | 2,400 | 2,401 | Native termination control |
| `0xFFFE` | 2,673 | 2,681 | Native page/wait control |

As a mechanical comparison, 263 of the 541 changed records have identical
remaining ordered halfwords after filtering only `FFF0`, `FFF8`, `FFFA` and
`FFFF` values. Filtering `FFF8` and `FFFF` alone accounts for 55 records;
including `FFFA` accounts for 105. These are nested counts, not quantities to
sum. They substantiate substantial control removal/repacking, but do not
explain the other 278 records or establish a complete script grammar.

The additional `FFFF` values must not all be called visible newlines: some
occur after termination or in fixed allocation slack. A raw halfword inventory
also cannot interpret variable-width command payloads correctly. Some original
intervals show mixed byte-alignment patterns, so a naive word diff produces
apparent character substitutions that require grammar-aware investigation.

## Native parser evidence

The actual JP dialogue task begins at `0x0805E8E4`. Its verified dispatch code:

- `0x0805EC4C..0x0805EC5A` recognizes `FFFE` and switches to page/wait state 4.
- `0x0805EC60..0x0805EC9A` recognizes `FFFF`, advances a line or changes to
  state 4 when the line limit is reached, then advances the script by two bytes.
- `0x0805EC9E..0x0805ECAC` recognizes `FFFA`, stores speed 10 and advances
  the script by two bytes.
- `0x0805ECC8..0x0805ECEA` recognizes `FFF8`, stores speed 1 and advances
  the script by two bytes. The same region recognizes `FFFD` as termination.

The pinned regional-source guide also identifies JP `0x0801A1F4` as the
16-bit glyph counter: it stops on `FFFD` or a halfword with bit 15 set. These
observations distinguish native control values from guessed GB2312/Shift-JIS
character encodings.

`FFF0` has no identified dedicated branch in the inspected dialogue dispatch.
Removing it could address malformed or untranslated control streams, but this
note does **not** establish its intended semantics, prove the cause of screen
corruption, or certify every modified conversation. The repair's filename is
an author label; full dialogue rendering still needs individual runtime checks.

## The 512-byte repair fragment runs during saving

JP `0x0807A9AC..0x0807AA94` is the native character save routine. It allocates
two 4 KiB temporary buffers, copies character state from `*0x03003580` with
length `0xCAC` into one, copies associated state from `*0x030042D0` with length
`0x51C` into the other, appends complemented modulo-256 byte sums, programs
the character's sector and that sector plus eight, verifies the writes, and
frees the buffers. This is not a stat-menu closing or framebuffer-copy hook.

The first repair fragment is entered at original ROM offset `0x7A9D2`, between
those two copies. It copies exactly 512 bytes using BIOS CpuSet from
`*0x03005E18` to `(*0x030042D0) + 0x1DC`, then resumes at `0x0807A9D4`.
That updated associated state is subsequently copied and checksummed for Flash.

`0x03005E18` is the live **ground-item pool pointer**, not the player's bag or
warehouse. Actual JP code at `0x0805B7A4` dereferences it and iterates sixteen
32-byte records, reading active flags at `+0x0A` and drawing the 16-byte item
payload at `+0x10`. JP `0x0805B818` frees the same pool. The pinned source guide
describes the corresponding allocation as 512 bytes for sixteen ground-item
records. The strongest supported interpretation is therefore that this repair
refreshes ground-item state before persisting the associated save block.
Cold save/load tests are needed to establish precisely which ground-item
scenarios are fixed; it does not implement a shared warehouse.

## The second repair fragment changes a player-input predicate

The hook at ROM `0xEE04` replaces an input-mask intersection test. Nearby
native code first examines `0x40/0x80/0x20/0x10` directional bits. The original
branch depends on whether the halfwords at player `+0x18` and `+0x20` intersect.
The repair preserves that test and, when its result is zero, additionally tests
bit `0x100` of the first halfword before returning to the original conditional
branch at `0x0800EE0C`. Thus its logical condition expands from
`(a & b) != 0` to `(a & b) != 0 || (a & 0x100) != 0`.

This proves the predicate change. It does not by itself establish a full
gameplay feature name or demonstrate the claimed bug fix. Those require a
targeted input replay. The separately reproduced forge Up-navigation regression
at `0x7FF84` is documented in `soul-forging-flow-analysis.md` and must not be
conflated with this predicate.

## Reproducible private evidence

Under the external analysis directory, `repair-resource-summary.json`,
`repair-resource-token-counts.json`, `text-repair-analysis.json`, `diffs.json`
and `repair-native-dialogue-parser.asm` contain the counts, exact ranges and
checked native instruction context. Source guidance comes from
`MatyMeatBoy/SS2Decomp` at revision
`42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b`, including
`src/code_0805D094.c`, `src/code_08073E2C.c`,
`src/code_0805A630.c` and `src/regions/jp/jp_only.c`.
