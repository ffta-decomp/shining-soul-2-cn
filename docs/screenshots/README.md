# Selected gameplay captures

The owner explicitly authorized the following real gameplay screenshots for
the root Chinese and English READMEs. This is a narrow exception to the normal
no-captures rule, not permission to import ROM resources, fonts, tile atlases,
arbitrary screenshots, emulator states or RAM dumps.

| Allowed file | Intended evidence |
| --- | --- |
| `gear-accessory-empty.png` | GEAR05 matching native slot background and ACC caption |
| `gear-accessory-equipped.png` | GEAR05 native dual-accessory equipment and icon alignment |
| `warehouse-owner-1.png` | Owner 1 indicator and native warehouse UI |
| `warehouse-owner-2.png` | Owner 2 indicator and distinct personal warehouse |
| `warehouse-five-pages.png` | Full five-page sidebar with owner indicator visible |

Accepted avatar build 09 SHA-256:
`f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4`.
The three warehouse images are actual 240×160 emulator captures from this
exact ROM. The two GEAR images use the separately pinned GEAR05 ROM
`90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1`.
None is a mockup. Their source capture names and SHA-256 values are recorded in
[`manifest.json`](manifest.json) and match the published files.

Exact-candidate runtime acceptance covers owner A/B indicators, 1–5 pages,
held-item rules, cross-owner transfers, native saving and independent
battery-only cold loads of both roles. The screenshots establish visible
layout; battery persistence is supported by the separate test-fixture manifest
and external runtime report. The route uses controlled native NPC entry rather
than claiming natural navigation. No ROM assets, font atlases, RAM dumps or
emulator state files are included here.

The five-page image is a controlled capacity-layout test: only the isolated
process capacity was set to five and the native sidebar refreshed. It does
not claim five pages were purchased through native gameplay in this fixture;
the input battery was preserved and this branch was not saved.

GEAR05 equipment screens start with the authorized accessory test battery in a
fresh core. Empty slots and actual button-equipped rings are shown; the second
image follows native exit/reopen. Inventory, shop, bank and forge screens were
also checked separately: all 362 opaque native background/label pixels match
the original accessory art. Transparent corners expose the world underneath
and are excluded from that artwork comparison. Dual stats, ordinary save and
fresh-core battery-only reload passed on this candidate.
