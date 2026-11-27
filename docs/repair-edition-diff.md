# PGCG repair edition: expansion and inserted instructions

This is a binary comparison of the user-supplied original PGCG and
PGCG + suni007 repair editions, not an assertion about the original author's
intent. The selected working language is Simplified Chinese. Keep the input
hashes distinct from the new health-bar or enhancement builds.

## Inputs and expansion

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| Original SC | 16,777,216 | `8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9` |
| Repair SC | 33,554,432 | `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` |

The archive labels use **128 Mbit** and **256 Mbit**, corresponding to 16 MiB
and 32 MiB. They do not mean 128 or 256 megabytes.

The repaired image retains the first 16 MiB and appends another 16 MiB. The
appended half contains only two short occupied code/data spans:

| File offset, half-open | CPU address | Bytes | Content |
| --- | --- | ---: | --- |
| `0x01000000..0x01000028` | `0x09000000` | 40 | Thumb instructions and three RAM/continuation literals |
| `0x01000028..0x01000040` | — | 24 | Zero gap |
| `0x01000040..0x01000060` | `0x09000040` | 32 | Thumb condition extension, alignment and continuation literal |
| `0x01000060..0x02000000` | — | 16,777,120 | Zero fill |

The two occupied spans total 72 bytes, within a 96-byte envelope; only 61
bytes in the entire appended half are nonzero. The SC and TC repair images
have byte-identical appended halves. This is not a new 16 MiB graphics pack,
script expansion or larger save area.

The new routines use addresses at `0x09000000`, which map just beyond the
old 16 MiB file boundary. Thus the old-sized file cannot contain them at
those offsets. Padding the larger file to 32 MiB is the layout actually used
by the supplied repair. **The instructions themselves need only a few dozen
bytes; they do not intrinsically require 16 MiB of new data.** No author note
was supplied explaining why this particular placement/padded size was chosen.
An alternative placement in independently verified free space would be a new
patch design, not exact reproduction of this repair.

GBA address/header and BIOS interpretations follow
[GBATEK](https://mgba-emu.github.io/gbatek/). File padding alone does not prove
a region is unused by computed addresses, and expansion is separate from
physical-cartridge/save compatibility.

## Existing-image changes

The common first 16 MiB has **95,360 changed bytes** in SC:

- **14** instruction/literal bytes at five small sites below `0x80000`.
- **95,346** bytes within pointer-delimited resource streams,
  `0x368938..0x38E932` inclusive.

The latter count is largely shifted data after control-sequence edits, not
95 KB of new machine code. Detailed control-word counts and native parser
evidence are in [repair-resource-analysis.md](repair-resource-analysis.md).
No Japanese retail reference was supplied, so this comparison cannot separate
all earlier translation changes from the retail game.

## Routine 1: synchronize ground items before saving

Original instructions near ROM `0x7A9D0` load a native pointer through a
literal at `0x7AA78`, then dereference it. The repair changes:

| ROM offset | Original | Repair |
| --- | --- | --- |
| `0x7A9D2` | `ldr r1, [r0]` | `mov pc, r0` |
| `0x7AA78` | Literal `0x030042D0` | Literal `0x09000000` |

The prior literal-load instruction now fetches the inserted routine's address.
`mov pc` preserves Thumb state; the destination is consequently an even Thumb
address in this original repair. This differs from the new project's explicit
`BX` bridges, which use odd typed Thumb function targets.

Inserted code, with literal data separated from instructions:

```asm
09000000  ldr  r0, [pc, #24]       ; literal 0x030042D0
09000002  ldr  r1, [r0]           ; replay displaced native dereference
09000004  push {r0, r1, r2, r3}
09000006  movs r2, #0xEE
09000008  lsls r2, r2, #1         ; r2 = 0x1DC
0900000A  adds r1, r1, r2         ; destination = *0x030042D0 + 0x1DC
0900000C  ldr  r0, [pc, #16]      ; literal 0x03005E18
0900000E  ldr  r0, [r0]           ; source = live ground-item pool
09000010  movs r2, #0x80
09000012  lsls r2, r2, #1         ; 0x100 halfwords
09000014  swi  0x0B              ; CpuSet: copy 0x200 bytes
09000016  pop  {r0, r1, r2, r3}
09000018  ldr  r2, [pc, #8]       ; literal 0x0807A9D4
0900001A  mov  pc, r2            ; continue native save routine

0900001C  .word 0x030042D0
09000020  .word 0x03005E18
09000024  .word 0x0807A9D4
```

Actual JP function `0x0807A9AC..0x0807AA94` is the character-save writer.
It allocates two 4 KiB buffers, copies `0xCAC` bytes of primary saved state
from `*0x03003580` and `0x51C` bytes of associated state from `*0x030042D0`,
computes complemented-byte checksums, and writes/verifies Flash sectors for
the selected slot and its companion slot. The insertion occurs before the
second state's copy/checksum.

The source pointer at `0x03005E18` is the live **ground-item pool**, verified
by JP code `0x0805B7A4` iterating 16 records at stride `0x20`, using the
item payload at record `+0x10`; its native allocator reserves `0x200` bytes.
It is **not** the personal warehouse.

The observed effect is therefore:

```text
before serializing associated saved state:
    copy 16 live ground-item records (512 bytes)
    into associated_state + 0x1DC
continue the native buffer copy, checksum, Flash write and verification
```

This supports a save-synchronization interpretation. It does not by itself
prove which reported gameplay bug the author intended to fix, that all item
states reload correctly, or that physical hardware was tested.

## Routine 2: extend an input condition

At ROM `0xEE04`, the original eight bytes execute two halfword loads, an AND
and a zero comparison. They become a far-jump stub:

```asm
0800EE04  ldr r0, [pc, #0]
0800EE06  mov pc, r0
0800EE08  .word 0x09000040
```

The inserted routine replays the native test and conditionally adds another:

```asm
09000040  ldrh r0, [r7, #0x18]
09000042  ldrh r2, [r7, #0x20]
09000044  ands r2, r0
09000046  cmp  r2, #0
09000048  bne  0x09000056
0900004A  push {r1}
0900004C  movs r1, #0x80
0900004E  lsls r1, r1, #1         ; mask 0x100
09000050  ands r1, r0
09000052  cmp  r1, #0
09000054  pop  {r1}               ; leaves comparison flags intact
09000056  ldr  r0, [pc, #4]
09000058  mov  pc, r0             ; flags reach native BNE at 0x0800EE0C
0900005A  .hword 0
0900005C  .word 0x0800EE0C
```

In pseudocode, the continuation's zero/nonzero condition changes from:

```text
(u16(r7+0x18) & u16(r7+0x20)) != 0
```

to:

```text
((u16(r7+0x18) & u16(r7+0x20)) != 0)
    OR ((u16(r7+0x18) & 0x100) != 0)
```

This exact predicate extension is proven by the bytes and flags. The caller's
full input-state semantics and intended gameplay correction remain to be
established. `0x100` resembles a GBA key mask, but that resemblance alone is
not enough to name a button-level feature here.

## Remaining two immediate edits

| ROM offset | Original → repair | Known context |
| --- | --- | --- |
| `0x7D638` | `movs r0, #0` → `movs r0, #13` | Argument before native item-location helper `0x0807C604`; precise user-visible purpose remains under investigation |
| `0x7FF84` | `movs r0, #0x40` → `movs r0, #0x20` | Native forge currency-panel navigation; confirmed Up-key regression |

The Up regression is independently reproduced with an explicitly synthetic
UI-state fixture: Up returns original PGCG state 17 to state 16/cursor 1,
whereas the repair stays at state 17/cursor 0. Left behaves identically. The
new combined enhancement profile restores the original Up mask; the accepted
health-bar-only prototype preserves the supplied repair exactly at this site.

## Traditional edition difference

The TC repair has one additional changed resource-pointer byte at ROM
`0x391874`. Do not silently apply an SC correction or hook plan to TC. Its
appended instructions are identical, but resource-pointer validation remains
edition-specific.

## Reproduction and retained evidence

All raw ROMs, extracted streams, savestates, screenshots and instruction dumps
remain in the external analysis directory. Source documents retain hashes,
offsets, short annotated instruction listings, measured counts and explicit
uncertainty. The private evidence includes `intake.json`, `diffs.json`,
`fixed-extension.asm`, `hook-observations.json`,
`soul-forging-research/flow-byte-evidence.json`, the resource-control analysis,
and `forge-up-regression-synthetic/report.json`.

Future repair-edition audits should compare against these exact input hashes,
keep new feature writes separate, and update this document when a presently
unknown caller/control-token meaning is verified. Do not promote static
observations into a blanket claim that every repair change is beneficial.
