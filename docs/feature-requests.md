# Requested gameplay features

## Current priority: enemy health bars

The owner requested a first prototype after ROM analysis, with isolated
emulator testing based on the existing FFTA workflow. Use the Simplified
Chinese repair edition as the investigation baseline and keep the original
PGCG translation available for comparison. That first prototype is implemented
and verified against the exact candidate ROM in the initial slime encounter;
see `enemy-hp-trace.md` and `emulator-testing.md`.

Identify native current/max HP, actor activity, screen coordinates and draw
ordering before adding a compact bar. Exclude inactive or dead actors and
off-screen actors; bound width and avoid division by zero. Preserve native
rendering and existing repair code. Validation needs a real encounter and
screenshots for full, reduced and depleted HP tied to a recorded candidate hash.

## Current investigation: use souls in forging

The supplied conversation screenshot proposes allowing a weapon in the first
forging slot and a soul in the third. Confirming forging consumes the soul and
adds its level to a weapon suffix value. The conversation mentions that a
separate modification converted the soul equipment slot to an accessory slot;
that modification has not been supplied or identified in these four ROMs.

Native item and forging flows have been investigated; a concrete proposal is
in `soul-forging-plan.md`. No soul-forging implementation is installed.
