# Selected gameplay captures

The owner explicitly authorized the following real gameplay screenshots for
the root Chinese and English READMEs. This is a narrow exception to the normal
no-captures rule, not permission to import ROM resources, fonts, tile atlases,
arbitrary screenshots, emulator states or RAM dumps.

| Allowed file | Intended evidence |
| --- | --- |
| `warehouse-owner-1.png` | Owner 1 indicator and native warehouse UI |
| `warehouse-owner-2.png` | Owner 2 indicator and distinct personal warehouse |
| `warehouse-five-pages.png` | Full five-page sidebar with owner indicator visible |

Accepted avatar build 08 SHA-256:
`3c264e38053a03b89a3cb5ec6a785e4b35e54df79dbafdbf4037b49eade9795f`.
All three files are actual 240×160 emulator captures from this exact ROM, not
mockups. Their source capture names and SHA-256 values are recorded in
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
