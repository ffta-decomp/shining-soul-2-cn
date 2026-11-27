# Soul forging: item representation investigation

Status: read-only investigation for review; no soul-forging code or ROM change
has been implemented. Findings below apply to the fixed simplified-Chinese AU2J
input, SHA-256
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.

## Source and evidence

The guide source was SS2Decomp revision
`42f75d70933a0dbf45dbb22f0b0c5eb3fffe0f3b`, specifically
`src/code_0805A630.c`, `src/code_0805D094.c`, `src/code_0805FB7C.c`,
`src/code_0807A5D4.c`, `src/code_0801AAF8.c`, and `src/code_0800CF58.c`.
These European-source names were treated as hypotheses until checking the JP
instructions. The JP resource definitions and save layout differ substantially.

Private provenance, disassembly and the 40-entry soul metadata inventory are
under
`/Users/bhe/projects/ffta_data/shining-soul-2-analysis-20261127/soul-forging-research/`.
The source guide's repository is
[SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp).

## Verified item fields

The native inventory/menu item record is 16 bytes. These same bytes have
different meanings for different item kinds; do not reinterpret a soul as a
weapon or confuse template metadata with instance fields.

| Offset | Width | Meaning relevant to this feature | JP evidence |
| --- | --- | --- | --- |
| `+0x00` | u16 | Item kind: weapon 2, soul 7 | Native name/icon dispatch and equipment path |
| `+0x02` | u16 | Definition ID | Native resource lookup callers |
| `+0x04` | u16 | One-based modifier definition index for weapons; zero means absent | `0x080607AC`, resource category `0x13` |
| `+0x06` | u8 | Weapon name's numeric `+N` and its scaling index | `0x08060796`; name formatting `0x08060A96..0x08060B1A`; price reader `0x0805B5A2` |
| `+0x07` | u8 | Separate grade/prefix property | Native name reader `0x0806079A` and independent price scale |
| `+0x08` | u8 | Broken/unidentified-style flag consumed by native eligibility and name/value code | Native name reader `0x08060792` and weapon eligibility |

The requested numeric enhancement is `item[6]`. It is not the halfword at
`+4`: that halfword selects another named modifier and is conditionally
decremented only when nonzero before category-`0x13` lookup. In particular,
zero is not an invitation to decrement an unsigned byte to 255.

JP `DrawFormattedItemText` is at `0x080606CC`. The weapon branch reads the
fields above. Its numeric formatting emits the native plus glyph `0x00A3`
followed by a digit or native high-value numeral, then the text terminator.

## Soul classification and level

Soul items are native kind **7**, not kind 8. Kind 6 is the ring equipment path;
kind 8 selects the separate category-`0x12` collection/special-item resources.
The unmodified soul equipment path resolves category `0x11` from the soul ID.

JP resource lookup wrapper `0x08006D98` calls dispatcher `0x080069C0`.
Its category-17 branch (`0x08006AF8..0x08006B14`) computes:

```text
soul_definition = 0x083E664C + soul_id * 0x188
packed = u32(soul_definition + 0x17C)
soul_level = packed & 0xF
soul_kind = packed >> 4
```

This is also checked at the native JP player reader:
`0x08010F62..0x08010F74` reads the current character pointer from
`0x03003580`, reads equipped soul ID at character `+0x13A`, and resolves
category `0x11`. `0x08010F7C..0x08010F84` reads definition `+0x17C` and
masks with 15; `0x08010F94..0x08010F96` shifts the same word right by four
for the soul kind. The level is therefore definition metadata, not `soul[6]`.

The table interval up to the next definition base contains exactly 40 records:
eight soul kinds with five levels each. Their low nibbles are 1, 2, 3, 4, 5.
For example, IDs 0..4 contain packed values `0x71..0x75`, IDs 5..9 contain
`0x01..0x05`, and IDs 10..14 contain `0x11..0x15`. A future implementation
must validate the ID before reading this table.

## Safe enhancement range

JP `CalculateItemValue` is at `0x0805B4C0`. It directly indexes the numeric
enhancement scale at `0x084C002C` using item byte `+6`; the next independent
grade scale begins at `0x084C0080`. This establishes 21 valid u32 entries,
indices **0..20**, for the confirmed enhancement table. Values above 20 would
read into another table, even though the item byte can physically hold 255.

Use 20 as the conservative prototype ceiling. This is supported by the
confirmed table boundary; it is not a claim that every native consumer and
every enhancement-producing path has been audited. Overflow policy still
needs review: reject a recipe exceeding 20, or cap at 20 and explicitly define
whether a partly used soul is consumed. Do not silently wrap the byte.

## Persistence and transaction boundaries

The proposed change can fit the existing 16-byte item record, without adding a
new save field: preserve the weapon record and change only `+6`, then remove
the selected soul after successful placement. This is a representation-level
observation, not completed save/reload acceptance. The exact JP save write/read
path, native checksum coverage, and cold-load persistence of a modified item
remain unverified in this investigation.

The native forge interaction is a multi-state transaction, not just the random
item generator. Its original three-input acceptance/consumption must not be
reused blindly for `weapon / empty / soul`: retaining the weapon and consuming
only the soul requires its own reviewed eligibility and commit behavior.
Cancel, full bag, invalid soul ID, broken weapon, cap overflow and failed output
placement must be checked before a destructive inventory update. Existing
unrelated item bytes should be preserved exactly.

No fixture with naturally acquired souls or a committed enhancement was used
here. Before implementation acceptance, compare the native displayed weapon
name/stat, source/return-slot identity, consumed soul count and a native
save/exit/cold-load cycle using the exact candidate hash.
