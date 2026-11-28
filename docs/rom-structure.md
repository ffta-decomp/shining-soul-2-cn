# ROM structure and repair baseline

The selected baseline is PGCG Simplified Chinese plus suni007 repair, 32 MiB.
Keep the original translation for comparison; “repair” does not mean every
change improves gameplay. All offsets in this document are hex.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| PGCG SC | 16,777,216 | `8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9` |
| Repaired SC | 33,554,432 | `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` |
| PGCG TC | 16,777,216 | `965059ae11fccc621f6fd06fa39005d908ae93254f1a565c8e90e7656491fc0c` |
| Repaired TC | 33,554,432 | `9c8a4824c994617173817065f99dc13d1c774a8b2f6b2f48630829eedaedd346` |

## Header, startup and resource indexing

All four headers identify `SHININGSOUL2`, `AU2J`, maker `8P`, revision 0 and
valid complement `32`. ARM startup branches to `080000C0`, initializes IRQ/System
SP at `03007FA0/03007E60`, installs the IRQ pointer at `03007FFC`, then enters
Thumb `08000618` through `BX 08000619`. This does not make arbitrary hook sites
safe. Header/CPU interpretation follows [GBATEK](https://mgba-emu.github.io/gbatek/).

Resolver `08006B4C` reads selector `03003510` and chooses tables `08391260`,
`083931AC`, `083949B8`, `083951BC`, `083939B0`, `083941B4`, indexed by low 16 bits
of a resource ID. The selector's semantic role is not established. The first
1,493-pointer run is increasing, distinct and even, targeting
`08368574..0839122C`; those pointer words are unchanged by repair.

## What the repair actually changes

The common first 16 MiB differs by **95,360 bytes**: 14 code/literal bytes and
95,346 resource bytes at ROM `368938..38E932`. Of 1,493 pointer-delimited records,
541 change and 952 do not. Fixed-size records can shift many bytes after one
removed command; byte-diff volume is not new gameplay-code volume.

| ROM offset | Verified change / limit |
| --- | --- |
| `EE04` | Far stub to `09000040`, return `0800EE0C`; extended predicate described below |
| `7A9D2`, literal `7AA78` | Redirect to `09000000`, then return `0807A9D4` |
| `7D638` | `0020→0D20`: native placement location 0→13; active bag record vs staged bank record, detailed below |
| `7FF84` | Input mask `40→20`; controlled original/repair comparison confirms forge Up-navigation regression; GEAR restores `40` |

The upper 16 MiB contains only two occupied spans: `1000000..1000027` and
`1000040..100005F` (61 nonzero bytes). Both repaired languages have identical
upper halves; bytes from `1000060` onward are zero. Preserve both fragments
and the reserved first `100` bytes when placing new payload. Padding alone
is not proof that runtime address calculations never reach a region.

The first fragment copies `200` bytes from `*03005E18` into associated-save
buffer `+1DC`, preserves r0–r3 and resumes native Save. Native rendering
`0805B7A4` identifies that source as 16 ground-item records of stride `20`,
not a warehouse. Native Save `0807A9AC..0807AA94` uses paired 4 KiB buffers,
primary `CAC`, associated `51C`, and checksums. The fragment repairs this
copy path; its existence is not physical Flash acceptance.

The second fragment tests halfwords at r7 `+18/+20`: first their AND, then
bit `100` of the first value if the AND is zero. Its condition-code behavior
is proven; the gameplay meaning remains unknown. Original Thumb `MOV PC`
returns preserve instruction state with even targets; new `BX` imports must
use the correct Thumb bit rather than copy that convention blindly.

Placement `0807C604` dispatches through `0807C620`: location 0 enters `0807C664`
and writes 16 bytes to `character+158+16*index`; location 13 enters `0807C754`
and writes to `manager+104+16*index`. At the repaired call, r1 is manager `+20`
(source index), r2 is held item `+F4`; the preceding branch caps a bag currency
stack at 100,000. At native placement entry, a controlled same-state test with
index 1 confirmed location 0 overwrites only bag1, while 13 writes only staged
bank1; each copies the exact held 16 bytes, without Flash/heap changes.
The dispatcher is byte-identical in original/repair/combined ROMs.
A cold-start, native-button overflow experiment now establishes the repair's
purpose in one concrete case: bag24 has 99,999 gold, bank1 has 1,000 and bag1
contains a herb. Withdraw bank1 and merge into bag24. At `7D638`, r1 is the
**bank source index 1**, not the bag destination index 24. Original location0
replaces bag1 with 999 gold while leaving bank1 at 1,000: 101,999 total and a
lost herb. Repair location13 preserves the herb and leaves bank1 at 999:
100,999 total, conserving the input. Both outcomes survive native Save and
fresh-process battery-only load. Initial amounts and NPC entry are controlled;
all transfers use buttons. This is a bank-currency fix, not a Soul-forging fix.

## Resource commands: evidence and unknowns

Native dialogue interpreter `0805E8E4` establishes these commands:

| Word | Native role / relevant code |
| --- | --- |
| `FFFE` | Page/wait, `0805EC4C..0805EC5A` |
| `FFFF` | Newline/line-limit wait, `0805EC60..0805EC9A` |
| `FFFA` | Speed 10, `0805EC9E..0805ECAC` |
| `FFF8` | Speed 1, `0805ECC8..0805ECEA` |
| `FFFD` | Termination; also recognized by glyph counter `0801A1F4` |
| `FFF0` | Meaning unconfirmed |

Across the analyzed streams, FFF8 occurrences fall 7,248→829, FFFA 646→22,
FFF0 1,459→1, while FFFF rises 3,532→15,761. These counts include record slack;
FFFF count is not a count of visible new lines. Filtering FFF0/FFF8/FFFA/FFFF
makes 263 of the 541 changed records word-sequence equivalent. The remaining
278 are not explained by that test. Mixed-width commands remain possible;
do not decode all bytes as a fixed-width glyph stream or claim full dialogue
correctness. No exhaustive visual proofreading has been performed.

Original SC/TC differ by 30,086 bytes at `8D966C..9113E3`, a graphics/font
candidate unchanged by repair. Repaired TC also changes one resource-pointer
byte at `391874`; SC hooks/resources are not automatically valid for TC.

## Build implications

Use the complete baseline hash plus expected original bytes for each hook.
New ARM7TDMI freestanding C/ASM and build profiles belong in this project;
FFTA addresses, structs and RAM ownership do not transfer. BPS supports writes
above 16 MiB and authenticates source/target/patch checksums; see the
[BPS specification](https://floating.muncher.se/byuu/bps/bps_spec.html).

`FLASH512_V131` at ROM `367F80` is a library marker, not save/reload proof.
Accepted emulator persistence and the exact original-format SAV layout are
recorded separately in [testing](emulator-testing.md) and
[implementation](implementation-handoff.md). Physical hardware and all repair
claims beyond the observations above remain unverified.
