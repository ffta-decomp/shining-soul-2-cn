# Initial structure and baseline decision

## Selected input

Use the **Simplified Chinese PGCG + suni007 repair edition** for the first
enemy-health-bar prototype. The unmodified PGCG translation remains a separate
comparison profile. This choice retains the existing repair work while making
all new changes relative to one authenticated input. The repair's actual
gameplay effects are not yet accepted by emulator regression.

The user supplied four ZIP archives in `/Users/bhe/projects/ffta_data`.
Each contains exactly one GBA image. Local analysis copies and private evidence
are in `/Users/bhe/projects/ffta_data/shining-soul-2-analysis-20261127`.
Archive member names, archive hashes, ROM SHA-1/CRC32 and sizes are recorded in
that directory's `intake.json`. Original archives remain unchanged.

| Profile | ROM bytes | SHA-256 |
| --- | ---: | --- |
| `pgcg-sc` | 16,777,216 | `8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9` |
| `pgcg-suni007-sc` | 33,554,432 | `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` |
| `pgcg-tc` | 16,777,216 | `965059ae11fccc621f6fd06fa39005d908ae93254f1a565c8e90e7656491fc0c` |
| `pgcg-suni007-tc` | 33,554,432 | `9c8a4824c994617173817065f99dc13d1c774a8b2f6b2f48630829eedaedd346` |

## Header and startup: observed

All four images have title `SHININGSOUL2`, game code `AU2J`, maker `8P`, fixed
byte `0x96`, unit code zero and revision zero. Their header checksum is `0x32`
and matches the computed complement. Their 156-byte logo regions share
SHA-256 `08a0153cfd6b0ea54b938f7d209933fa849da0d56f5a34c481060c9ff2fad818`;
the analyzer does not independently authenticate that logo against a retail dump.

The first ARM instruction is `0xEA00002E`, branching to `0x080000C0`.
Startup initializes IRQ SP to `0x03007FA0`, System SP to `0x03007E60`, writes
the IRQ-handler pointer slot at `0x03007FFC`, then uses `BX` with literal
`0x08000619` to enter Thumb code at `0x08000618`.

Thumb startup calls the BIOS wrappers at `0x080B9A98` (RegisterRamReset)
and `0x080B9A88` (CpuSet), then initializes native state. These identify a
usable mixed ARM/Thumb image; they do not identify safe arbitrary hook sites.
Header and BIOS interpretation follows [GBATEK](https://mgba-emu.github.io/gbatek/).

## What changed in the repair edition

Comparing **Simplified Chinese to Simplified Chinese**, the common first
16 MiB contains **95,360 changed bytes**. They split as follows:

| Area | Changed bytes | Observed change |
| --- | ---: | --- |
| Low instruction/literal sites | 14 | Five small edits described below |
| `0x368938..0x38E932` inclusive | 95,346 | Changes within pointer-delimited resource streams |
| Appended upper 16 MiB | Not part of the count above | Two short code/literal fragments, then zero fill |

Thus 99.985% of the changed bytes in the existing image are in the resource
area, not newly rewritten gameplay code. In the 1,493-entry contiguous pointer
run beginning at `0x391260`, **541 pointer-delimited spans changed and 952
did not**; those 1,493 pointer words themselves are unchanged.

Within changed spans, sequence comparisons repeatedly show removed `0xFFF8`,
`0xFFFA` and `0xFFF0` word patterns, shifted following data and added `0xFFFF`
padding. One verified small example removes an `0xFFF8` word and pads the end
while keeping the record's total size unchanged. This explains why a small
structural edit can produce many byte differences. It does **not** prove every
changed record follows one rule. Mixed-width commands remain possible; blindly
decoding the entire area as fixed-width character codes would be incorrect.

The exact commands' meanings and every changed dialogue have not been decoded.
The evidence supports resource-stream cleanup as the main bulk change; it does
not establish a 95 KB gameplay expansion, complete script equivalence or a
successful bug fix. Private details are in `diffs.json`,
`text-repair-analysis.json` and `hook-observations.json`.

The five small code/literal edits are:

| ROM offset | Observed behavior |
| --- | --- |
| `0xEE04` | Eight-byte far-jump sequence to existing repair fragment `0x09000040`; returns at `0x0800EE0C`. The fragment preserves the original AND test and additionally tests bit `0x100` when the first result is zero. Its UI meaning is not yet confirmed. |
| `0x7A9D2` | Replaces a load with a far jump using the preceding literal load. |
| `0x7AA78` | Redirects that literal to repair fragment `0x09000000`. The fragment reads native RAM pointers, copies `0x200` bytes using CpuSet, restores r0-r3 and continues at `0x0807A9D4`. |
| `0x7D638` | Changes an immediate argument from zero to 13 before calling `0x0807C604`. |
| `0x7FF84` | Changes an AND-mask immediate from `0x40` to `0x20`. |

Follow-up forge investigation identified the last edit as an input regression:
in a controlled, explicitly synthetic forge-state test, Up returns from the
currency area to the material slots in original PGCG but fails in the repair
edition. See `soul-forging-plan.md`. This does not invalidate the accepted
first-slime health-bar test, but disproves treating every repair edit as an
unqualified improvement. No input fix is present in prototype 03.

The appended half has **61 nonzero bytes**. Its occupied spans including
literal data are `0x01000000..0x01000027` and
`0x01000040..0x0100005F`. Everything at and beyond `0x01000060` is zero in
both repair images, and their entire appended halves are identical. Zero fill
is a candidate reservation, not proof that a region is unused by runtime
address calculations. Existing repair fragments must never be overwritten.

The SC/TC difference in the original translation is 30,086 bytes, confined to
`0x8D966C..0x9113E3`. The same area is unchanged by each repair; it is a
language-specific graphics/font candidate, not an authenticated font boundary.
The repair TC image also differs from repair SC at one resource pointer byte
at `0x391874`, which requires separate review before porting an SC hook to TC.

## Resource and save observations

Native resolver code at `0x08006B4C` dispatches on a six-way selector read from
`0x03003510`. Its branches choose resource pointer-table bases
`0x08391260`, `0x083931AC`, `0x083949B8`, `0x083951BC`,
`0x083939B0` and `0x083941B4`, then index a table using the low 16 bits
of an identifier. The selector's semantic meaning is not yet established.

The first contiguous 1,493-pointer run is increasing, has distinct, even
targets and points into `0x08368574..0x0839122C`. This is stronger evidence
than scanning pointer-like words alone. There are further native resource
tables, including a 209-pointer candidate run at `0x4BEF18`.

All four images contain `FLASH512_V131` at ROM offset `0x367F80`. Code near
`0x080B9AC8` also contains Flash-style command writes. No save layout,
successful native save/reload, or physical capacity has been accepted yet.

## Consequences for the new patch

Compile standalone freestanding ARM7TDMI C and any necessary native bridges;
do not import FFTA structures, RAM allocations or addresses. Every hook must
check the selected ROM hash and original bytes. Preserve all existing repair
sites and keep PGCG-original comparison builds distinct.

Use BPS for patch distribution: payload writes above the 16 MiB boundary need
a format suitable for the complete 32 MiB input. BPS also records source,
target and patch checksums; see [byuu's BPS specification](https://floating.muncher.se/byuu/bps/bps_spec.html).

Initial static analysis establishes neither monster HP structures nor a
working health bar. Those need native trace evidence and replay of the exact
patched ROM in an isolated emulator instance.
