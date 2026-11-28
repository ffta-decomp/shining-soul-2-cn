# Native hack research: six reference targets

This is a research ledger, not six newly implemented features. The reference is
[BV1yutC6PE3r](https://www.bilibili.com/video/BV1yutC6PE3r), uploaded by
哇你是谁怎么傻乎乎, duration 238 seconds. Bilibili's view API and locally
inspected video frames confirm the feature description. No modified-ROM sample
is required: all bindings below describe our authenticated JP-derived baseline,
**not an assertion about the video's patched instructions**.

Baseline: repaired SC SHA-256
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
Original SC comparison:
`8a7ebaa88682995fd7bf1bf8dc8e77a3f4fc4a9893a7639af953c553821d9ab9`.
Read addresses as CPU addresses, bytes in file order. ROM offset = address minus
`08000000`. Preserve inputs; controlled snapshots and generated batteries are
separate external files, each indexed by SHA-256. No game/video assets belong here.

## a. Custom difficulty: confirmed native entry, reference differences

| Location | Baseline bytes | Meaning / verification |
| --- | --- | --- |
| `0800C780` | `02480068400A0121` | Query global `03003518` bit9 |
| `08015EDC` | `F6F750FC002800D0C535` | Query then add197 for Advanced enemy definitions |
| Definition table `08440B58` | Record stride `24C` | Actor `+450` points to selected definition; current/max HP at `+5C/+1D6` |

At the same pre-query snapshot, use species r5=0 in both branches; toggle only
mode bit200 and continue unmodified native code to `08017D20`. Normal definition0
has HP30; Advanced definition197 has HP360. Tutorial definitions196/393 both
produce60: using only that encounter would conceal difficulty changes.

Native count table `08494FFC` independently scales HP/attack. Count1..4 gives
controlled HP60/108/144/180 and attack8/13/14/15. These are not real multiplayer
tests. At video00:28, the extra difficulty UI shows a three-person preset with
HP2.0 and attack1.2; these differ from our native count3 rates2.4/1.4. A custom
menu could select scaling/table parameters, but its actual implementation is
unknown. Do not blindly substitute player count or assume a third native mode.
See [native mode/resume guards](implementation-handoff.md#native-difficulty-and-hidden-class-research).

Related combat structure: enemy defense is actor `+1CE`, initialized from
definition `+17E` via actor `+382` at `0801C586` (`1C4BF0180088E723`).
Player-to-enemy damage `0801E37A` (`00880190`) loads it as D. The same native
attack/RNG with controlled D8/80/0 produces pre-element damage10/3/14.
This is defense sensitivity, not proof of a named defense spell or natural cast.

## b. Enemy HP display: implemented and independently accepted

The shared frame hook `08008B18` replaces `10B506480468002C`. Pool/mask are
`030057B4/030057BC`, actor stride454; HP/max at `+5C/+1D6`, team at `+1DC`.
Append bounded OBJ after the native walker, using native scene projection;
never treat mask membership alone as alive/visible. Current combined ROM passes
native HP60/50/41 and bar widths24/20/16. Menus and zero/dead HP suppress bars.
[Code/ownership](implementation-handoff.md) and [exact-ROM acceptance](emulator-testing.md)
cover this project's implementation; video sprites do not reveal its hook.

## c. Single-player friend mode: identify the item mechanism first

Video01:40 visibly uses the Force Link item: one carried, another dropped;
subsequent charged-A attacks interact with ground links/hidden objects.
This is distinct from ordinary friendly-team targeting or nearby-ally buffs.
The precise native item handler and peer/self gate remain under investigation.
Do not call actor-team manipulation or a fake multiplayer count a proven port.

An independently excluded mechanism is combat team at actor `+1DC`: in the same
native hit, team2 loses HP50→40 while neutral0/same-team1 lose none. This establishes
target filtering, not Force Link activation. No friend-mode patch is installed.

## d. Mobile bank: native lifecycle and real persistence proved

| Location | Baseline bytes | Role |
| --- | --- | --- |
| `080637E0` | `21F0A8FC` | Pause-bag call to `08085134` |
| `08032266` | `072052F0A0FF` | NPC bank uses `080851AC(7)`; argument4 means shop, not bank |
| `080851A8` / `080851A4` | `ADBF0708` / `05560808` | Inventory callback/finalizer |
| `08085220` / `0808521C` | `452E0808` / `7D560808` | Collection callback/finalizer |
| `0806335C` | `0C2800D19AE0` | Mapset12 rejects opening the bag |

Cold-boot the published two-role fixture; in its bedroom enter pause→Up bag.
At native task dispatch `08085192`, controlled arguments choose collection
callback `08082E45`, finalizer `0808567D`, arg7. The original pause wrapper
locks/restores the world and waits for signal `11201100`. Both modes request
manager624 and task stack800. Native bank open/copy-back are `08083348/080838A8`.
Closing clears manager `03006500`; free payload returns65928→59612→65928,
and opening/closing alone leaves Flash byte-identical.

Then native buttons move bag0 herb into bank1, close, ordinary Save, and cold-load
in a new process. Bag0 is empty, bank1 retains all16 bytes and both paired checksums
are valid; other seven role pairs are unchanged. This proves persistence of the
controlled dispatch route, not a released L-key feature or real linked play.
L already cycles native quick slots (`08060E22..08060E58`): sample held L only at
bag dispatch. Keep pause/scene/actor gates, including mapset12; do not bypass them.

## e. A concrete repair: bank gold overflow

At `0807D638`, original `0020` becomes repair `0D20`: native placement location
0→13. Dispatch `0807C604`, table `0807C620`, selects `0807C664` (bag) or
`0807C754` (staged bank). Arguments are source index r1 and held16-byte record r2.

Native-button test: bag24=99999 gold, bank1=1000, bag1=herb. Withdraw bank1 and
merge into bag24; source r1=1, remainder999. Original overwrites the herb and
leaves bank1=1000, producing total101999. Repair preserves herb and leaves bank1=999,
conserving100999. Both native-save/fresh-cold results agree. Initial amounts and
NPC entry are fixtures; no transfer-time item/register edits were used.
This proves one repair, not that every repair-edition change is beneficial.

## f. Classic forging and first-playthrough hidden class

Normal three-ore forging is byte-identical across the generator `080845DC..080850BC`.
With three kind9/id0 ores and10000 gold, both versions refund on No/B and preserve
three ores; Yes consumes payment/ores and produces the same item/RNG outcome.
The one input-region difference `0807FF84`, original `4020` vs repair `2020`,
is an Up-navigation regression restored by GEAR, not proof of a duplication bug.
"Classic forging bug" is still an unidentified exploit route, not disproved by
normal crafting passing. Commit points: `0808012E` currency removal,
`08080192` generation, `0808019A/1A2/1AA` ore removal, `080801B8` bag insertion.

Native forge accumulator has an exact measured rule (`08085044..080850A0`):
`08085044` begins `1798D6F73BFA041C`; generation call `08080192` is
`04F023FA10200021` including the following slot-removal arguments.
`clamp(acc + trunc((oreValuesSum + payment)/10) - trunc(resultValue/10),0,65535)`.
Observed native valuations: 3×10000, payment10000, result17400; acc20000→22260.
It is neither wallet balance nor simply payment/10. Item interpretations are
kind-dependent: currency uses u32 amount at record+4; do not decode every item
using the weapon's u16 modifier layout.

Hidden class gate reads any valid associated+4 bit1000 at `0807AC60`
(`0F4801684868000B`); creation `08003BD4` bytes
`9226F6006E443668002E01D008202860` permit rawclass8. Isolated old-format SAV
copies show flag+correct checksum→class8; same flag+bad checksum→ordinary class6.
For an eventual first-playthrough option, isolate this UI gate rather than
blindly marking a progress bit: `080590A0` writes that Normal level13 bit as
progress, with Advanced using a separate bank. No such option is installed.

## Evidence and reusable procedure

Native SAV64KiB has eight sector pairs n/n+8, each sector1000 bytes. PrimaryCAC
and associated51C payloads have complemented-byte-sum checksums immediately
after them; both must validate. CRC32 in our browser is a RAM stale-owner
fingerprint, not an invented native SAV field. SHA-256 identifies full artifacts.
For each experiment: authenticate input; capture precondition/PC/registers;
change one branch only; compare semantic records and unrelated bytes; use native
Save then fresh battery-only load for persistence claims. A snapshot is not a SAV.

Private evidence is indexed under external `research-native-flags-20261128/`
and `reference-v4-20261128/`. Keep commands, raw byte slices/disassembly, dumps,
positive/negative outcomes and hashes together. No modified input is reused as
an unmodified control. Failed exploration is retained and excluded from acceptance.
