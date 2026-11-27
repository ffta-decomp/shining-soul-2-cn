# Personal warehouse browser battery fixtures

These are generated test saves in the original 64 KiB native Flash format. They contain two distinct characters and personal warehouses. They are not user saves, emulator states, game resources, or the superseded canonical shared-warehouse format.

`before.sav` was created with the original fixed-SC native save writer. The Warrior has one warehouse page with its original spare weapon; the Magic-user has two pages with a herb. One explicitly controlled RAM currency change enabled the native 500-gold page purchase.

`after.sav` was written by browser candidate 09 after actual native bank button input deposited the Warrior's food into the Magic-user's warehouse and withdrew the Magic-user's herb into the Warrior's bag. The native bank was opened through a controlled nearby NPC callback and player-position fixture after a genuine battery cold boot. No original-state heap was loaded onto the patch. Each role was then verified in an independent fresh core from the output battery alone.

The foreign character's other payload and associated sector remain byte-identical. Uncreated slots remain unchanged. Before native Save, exporting Flash from the modified RAM fixture yields the original battery unchanged; this tests restart without saving, not an explicit in-game quit menu.

The manifest pins hashes, controlled inputs, expected records, the exact tested ROM, emulator source/library identities, and command/report hashes. The left half of the owner's native class portrait and its slot digit appear vertically in the gap between the two inventory panels, shifted two pixels left in candidate 09. The native right-side numbered selectors select pages of the same owner. L/R crosses to another created owner only at the page boundary and skips uncreated roles. Real screenshots show owners 1/2, all five native page capacities, and a held bank item; the capacity screenshots explicitly change RAM capacity and never save it.

Candidate 09 was replayed from a battery-only cold boot through native Save. Each role was then reloaded in a separate fresh core. Pixel comparison against the native layout outside the two new sprite rectangles found zero changed pixels. Save acceptance does not establish physical cartridge behavior.
