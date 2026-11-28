# Emulator acceptance and repeatable checks

COMBINED01 is accepted against repaired SC baseline
`45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989`.
Legacy GEAR05 and warehouse09 retain their separate historical acceptance.

| Profile | Accepted ROM SHA-256 |
| --- | --- |
| COMBINED01, Info on | `c4337dae9107b3f7d2ee229494df42cca138b84c1a7ed0ef4d20f92fd6197512` |
| COMBINED01, `--disable-info` | `dd87f107a27880293a6a9ce8dc192429e50b17fdd7c75bad4b02f5500b398ac8` |
| GEAR05, `pgcg-suni007-sc-enhancements.json` | `90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1` |
| Warehouse09, `pgcg-suni007-sc-warehouse-browser.json` | `f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4` |

## Short verification procedure

1. Build the chosen profile with an explicitly supplied, hash-matched ROM.
   Keep ROMs, build output and diagnostic captures external. Compare repeated
   ROM/payload/BPS outputs; check BPS replay against the exact input.
2. Run the actual-C policy/renderer/storage tests. Use `tools/build_native_probe.py`
   with explicit mGBA include/generated-include/library paths; use
   `tools/native_replay.py` with explicit probe, ROM, route and output directory.
   `tests/replays/initial-slime.json` is the natural first-enemy route.
3. For persistence, pass the matching battery through `--save-in`, use native
   buttons to save/quit, then start a **new process** with only ROM and saved
   battery. Read back items and native checksums without state or RAM edits.
4. Pin ROM, probe, core library, route/commands and battery hashes. Inspect
   rendered frames as well as memory. A generated capture is not acceptance.

A `.ss1` holds CPU/RAM, not this probe's battery backing store. Continuing a
fixture in another process still requires explicit matching `--save-in`.
Warehouse enlarges the character heap; use fresh-core old-format SAV boot,
not an unpatched or older-context memory state. Snapshot compatibility and
battery compatibility are separate properties.

## COMBINED01: same-ROM acceptance

Fresh cold boot used an external generated two-role battery and explicit native
Save after controlled test-item placement. No old memory snapshots were used.
A controlled stationary NPC callback enters the full native bank/forge menus;
subsequent equipment, transfers, recipe confirmation and saving use buttons.
This is not an unmodified walking-route test.

| Case | Actual result |
| --- | --- |
| One uninterrupted process | Equip rings 41/40, clean bank open/close, deposit food into B and withdraw herb, dirty close, forge +3 with level-2 Soul into +5, collect weapon and ordinary Save |
| Real battery cold load | Two new processes independently load A/B; rings, +5 weapon, consumed Soul and both banks persist; unrelated foreign bytes/sectors remain unchanged |
| Native effects | A retains modifier offset 0 +13, base offset 2 +8 and base offset `14` hex +40; B retains its zero deltas |
| Clean close and repeated use | Three bank open/close cycles each restore raw free span 55,560 and largest contiguous span 53,376; browser pointer returns to zero |
| Dirty close | Raw free span 53,848: the 1,712-byte difference is context 480+header16 and one dirty array 1200+header16; Save returns these allocations |
| HP bars | New no-SAV natural route observes native HP 60/50/41, max 60, bar widths 24/20/16; do not relabel this as the older 60/50/40 sequence |
| Paging/ownership | Owner portraits, page capacities 1..5, bank-held owner lock and bag-held transfers passed; five-page capacity is controlled, not a purchase proof |
| Context allocation failure | Oversized request at the exact allocator call fails naturally: original own-bank fallback, no Flash/heap change; closing/reopening succeeds |
| Dirty allocation failure | Item remains held and unconsumed, Flash/heap unchanged; native A retries successfully |
| Save scratch failure | Native save-failed message, Flash unchanged and pending edits retained; ordinary retry saves, then both roles cold-load correctly again |
| Info on/off | Four pages, author credits, L/R, B, ten cycles and Continue passed. Off Select is identical to idle; see [Info](title-info-analysis.md) |

The controlled failures alter only one allocation request size, leaving the
native allocator/free list intact. They are emulator failure fixtures, not
physical Flash fault tests. Seventy-seven host tests cover policy, bounded
render/storage, seven dirty owners, busy Load without live-data mutation,
queued-source lifetime, actual ARM linkage, Info-off removal and BPS replay.
Two builds match ROM/payload/BPS exactly; both legacy ROM hashes remain unchanged.
No runtime framebuffer or writable static section is allowed by the linker.

## GEAR05 positive and negative cases

| Check | Accepted result / refusal |
| --- | --- |
| Enemy HP | Natural first-slime route: HP 60→50→40, max 60, corresponding shortening bars; HP regression repeated on GEAR05 |
| Visibility | No bar on hidden status-screen actors or dead/zero-HP actors; normal field/menu return restores valid bars |
| Accessory UI | New slot and native ACC share full background, label and aligned item/cursor anchors in inventory/shop/bank/forge modes 2/3/4/6 |
| Two rings | Native UI equipped IDs 41/40; save and fresh-core load retained both and additive deltas: modifier offset 0 +13, base offset 2 +8, base offset `14` hex +40 |
| Legacy Soul | Existing kind 7 stays removable and inert; a new Soul cannot be placed into the accessory slot |
| Forging | +3 weapon + level-2 Soul gives +5; all other 15 weapon bytes, gold 400 and accumulator 20,000 unchanged; Soul consumed |
| Refusals | Wrong slots/types, invalid IDs/metadata, nonempty middle/currency/held input and enhancement overflow leave items unchanged |
| Repeated/cancel input | No/B cancels, stale pending state refuses, repeated confirmation cannot consume twice; held Right admission is latched until release |
| Native paths | Ordinary ore forging/RNG and native save paths retained; exact GEAR05 artwork, HP and ordinary save/cold regressions passed |

The committed [forge fixtures](../tests/fixtures/soul-forge/manifest.json) retain
forge02 provenance. A separate exact-GEAR03 writer reused its positive-result
CPU/RAM fixture with explicit battery input, collected the result through native
buttons, saved, then cold-loaded battery only: +5, consumed Soul, unchanged
other weapon bytes/gold/accumulator. Do not relabel those files as GEAR05
forged-result battery proof. GEAR05's forging UI/result and its accessory
save/cold checks are independent newer results. See the
[accessory manifest](../tests/fixtures/soul-accessory/manifest.json).

## Warehouse09 positive and negative cases

The [warehouse manifest](../tests/fixtures/warehouse-browser/manifest.json)
pins before SAV `deeeb21b2b576b0acd05a1e950181c96a762d5b9f110d50e3d178e70bf12fb8d`
and after SAV `6436e5db9efcaa64398723d89287f765557ad53bce782d7c9b749e3dc343c985`.
Both test roles were created and saved in the original native format. A fixture
currency edit funded the second page. Final entry cold-booted the exact patched
ROM, changed a nearby NPC callback/position, then used actual A to run the full
native bank lifecycle. This is a **controlled NPC fixture**, not natural walking
to the bank or a direct menu-initializer call.

Role A deposited food into B's warehouse and withdrew B's herb. Native Save
followed; two independent fresh cores loaded A and B from the same result SAV.
Items and one/two-page capacities matched. Foreign non-bank primary bytes,
its associated sector and unrelated sectors stayed byte-identical.

| Additional branch | Result / scope |
| --- | --- |
| Owner/page UI | Actual portraits for Warrior/Magic-user, owner digits 1/2, all native page capacities 1..5; indicator does not cover item cells |
| Ownership | Bank-held item cannot cross owners; bag-held deposit can; uncreated slots skipped; foreign page purchase refused |
| Conflicting keys | Owner navigation consumes simultaneous A/B/direction, avoiding mutation of the next owner |
| Unsaved edits | Closing without Save leaves exported battery identical; fresh-process restart discards pending RAM edits. Explicit in-game NoSave menu not tested |
| Failure paths | Host tests reject allocation failure, stale/invalid owner, checksum/verify failure and palette/OAM/queue exhaustion without unsafe fallback |
| Resource variants | Actual-ROM bounds/preparation checked for 9 classes×16 palettes =144 combinations; only selected appearances visually tested in-game |

Historical revision08 pixel comparison confined changes to the indicator.
Revision09 shifts both components two pixels left to `(164,60)` / `(164,80)`;
its exact-candidate screenshots, transfers/save and both-role cold reload were
repeated. [Curated screenshots](screenshots/README.md) and their manifest identify
which image belongs to which version; older evidence is not renamed.

Runtime memory snapshots measured 49,740 free payload bytes in visible bank,
48,524 after the first foreign mutation: exactly 1,200 payload plus a 16-byte
heap header. The character allocation is `EAC`. These are snapshots, not a
whole-game peak. `tools/inspect_heap.py` validates explicit RAM dumps; one
baseline has odd trailing boundary `0203FF01`, reported as an anomaly rather
than silently normalized. Host failure tests do not prove physical Flash
recovery. Multi-sector power-loss atomicity, hardware cartridges and multiplayer
remain unverified.

Build, host policy, rendered frames, native battery persistence and physical
hardware are distinct acceptance gates. See [implementation](implementation-handoff.md)
for bounds and [distribution](distribution.md) for permitted fixture/capture scope.
