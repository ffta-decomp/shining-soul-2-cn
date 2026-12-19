# Plus 0.11A balance report

Claws, spinning knives and ninja volleys after the knife reduction

BHE · 2026-12-19 · Tested build Plus 0.11A

## What the reduction preserves

In Plus 0.11A, every fighter knife charge attack uses 50% of its charged attack parameter. Animation, turn count, knockback and normal attacks remain. Charge level 7 offers an opener and eight spins, for nine attack opportunities. Position and collision still determine which attacks land.

This substantially reduces knife damage against a single target and makes short claw charge cycles more attractive. We accept the present distinction between rapid close-range claws, spinning knives that can cover several targets, and resource-efficient low-charge ninja volleys.

Coverage against several targets is a reason to retain the knife action and accept this reduction. The main benchmark covers one target. It neither measures a matched before-and-after reduction nor quantifies crowd clearing. Other weapons and spells also have multi-target attacks, so knives are not the only area option. Enemy count, size and movement warrant further testing.

## How the comparison was made

Fully equipped demonstration characters entered the training arena through native game menus and attacked an Advanced giant. Fighter claws, fighter knives and ninja knives each used seven release levels and two follow-up methods, giving 42 runs of 5,400 frames, approximately 90 seconds at 60fps.

To compare repeat cycles, the target was placed farther away in the same direction while charging, then kept about 10px from the player during release. Its HP was repeatedly restored to its native maximum of 4,500. Native RNG, hit checks, critical hits, passives and damage resolution remained active. The player took no damage in the main runs. These are controlled-contact results, not fixed free-combat DPS.

DPS means target HP lost per second. Net SP is the starting-to-ending difference over 90 seconds, including natural recovery. Each case is one continuous run, not multiple independent random seeds. Equipment and passives differ between characters, so compare methods within the same character.

## Follow-up input affects the result

A normal follow-up holds A again after the current charged attack ends. The native sequence performs a normal attack before starting the next charge.

An early re-press releases A, then holds it again during the attack animation to prepare the next charge. This usually skips the intervening normal attack. It shortens the release interval while losing that attack and spending SP more frequently.

## Results for the three setups

| Method | Average DPS | Net SP over 90s |
| --- | ---: | ---: |
| Claws L1, early re-press | 435.8 | 159 |
| Claws L1, normal | 365.4 | 95 |
| Claws L7, normal | 311.4 | 178 |
| Fighter knife L1, normal | 119.7 | 99 |
| Fighter knife L7, normal | 269.3 | 130 |
| Fighter knife L7, early re-press | 249.8 | 154 |
| Ninja knives L1, normal | 326.1 | 79 |
| Ninja knives L1, early re-press | 330.5 | 123 |
| Ninja knives L7, normal | 266.6 | 162 |

## Claws benefit from repeated level-1 charges

Among the 14 claw methods, level 1 with an early re-press produced the highest sustained result, 435.8 DPS. A normal level-1 follow-up produced 365.4 DPS while reducing net SP use from 159 to 95, making it the more economical option.

Release at charge level 1, hold A again during the attack, and release upon reaching the next level 1. The weapon skill remains fully learned. Level 1 here describes charge at release, not skill investment.

A supplementary pursuit run gave about 398.6 DPS at level 1, with 157 player damage and no scripted healing. Level 7 gave about 322.1 DPS, 2,235 player damage and four scripted heals. A simple controller pursued without active evasion, and passive counters contributed damage. These totals do not isolate charge damage, but show why position and interruption matter.

## Knives reward high charge and completed contact

Normal level-1 knife cycles produced 119.7 DPS, compared with 269.3 at level 7. After the reduction, low charges offer relatively little return. Higher charges provide more spins, a higher attack parameter and a higher knife post-hit multiplier, making a well-positioned full release more attractive.

An early re-press at level 7 gave 249.8 DPS, below the normal follow-up that retained an intervening attack, and used more net SP. The shorter release interval did not improve total output against this target with this equipment.

Spins also provide coverage. When one spin contacts several enemies, total return per release can increase. This remains a balance consideration here. No untested crowd-clearing multiplier is assigned, and nine opportunities do not guarantee nine hits.

## Ninja volleys favor low charge

Every nonzero charge level fires five knives. Higher charge changes the post-hit multiplier, from 0.6 at level 1 to 1.2 at level 7, while projectile count and release animation duration stay the same.

A normal level-1 follow-up produced 326.1 DPS versus 266.6 at level 7. Net SP use was 79 versus 162. In this close-range controlled sample, low charge was faster and more economical.

An early level-1 re-press produced 330.5 DPS, only about 1% higher, a difference smaller than interval variation, while net SP rose to 123. Retaining the normal attack was more economical when it could connect. At longer ranges that attack may miss, so the comparison must be repeated at the intended distance.

Successful shadow binding or debris stun can preserve enemy facing for a move behind the target and a backstab. That suggestion follows implemented mechanics. Casting and repositioning time were not included in this benchmark.

## What this report supports

We retain the 0.11A knife reduction for now. Low-charge claws and ninja volleys are attractive against one target. Knives retain high-charge, sustained spin contact and multi-target coverage as their main rewards.

This validates specific builds and a specific target, rather than ranking all classes. It does not cover every enemy, boss, elemental weapon, multiplayer or crowd-clearing scenario, and establishes no universal optimal input. Changed rules, equipment or targets require fresh verification.

## Sources and thanks

Thanks to MatyMeatBoy/SS2Decomp for the European decompilation reference. Attack counts and tasks reference code_080153A4.c; damage and post-hit scaling reference code_0801E244.c. Actual Plus behavior was checked through replay on the stated ROM version.

[SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp)
