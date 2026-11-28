# Source and distribution boundary

Public source target: https://github.com/ffta-decomp/shining-soul-2-cn

The repository distributes authored C/ASM, tools, profiles, tests and concise
implementation notes. ROM inputs are supplied separately and authenticated by
full SHA-256. Generated BPS/IPS files and ROMs stay external.

Two narrow owner-authorized exceptions apply:

- Five selected gameplay screenshots illustrate the README; identities and
  provenance are in [screenshots](screenshots/README.md). This does not authorize
  arbitrary captures, font atlases or resource dumps.
- Six generated test battery SAVs were explicitly authorized for public
  distribution on 2026-11-28. They contain dedicated fixture characters, not
  an existing user's progress. See the [forge](../tests/fixtures/soul-forge/manifest.json),
  [accessory](../tests/fixtures/soul-accessory/manifest.json) and
  [warehouse](../tests/fixtures/warehouse-browser/manifest.json) manifests.

Do not include original/modified ROMs, game-resource packs, extracted text,
fonts, glyph maps, palettes/graphics, emulator states or RAM dumps. Local
external evidence paths are provenance references, not bundled downloads.
Independently licensed inputs require pinned sources and license notices;
local access alone does not establish redistribution rights.

Before publishing, inspect explicit staged paths and all Git blobs across refs
and unreachable history for forbidden resources and secrets. Check Releases
and CI artifacts too. `.gitignore` does not remove previously tracked/history
assets. An earlier full-history audit found no prohibited assets; repeat it
for each new distribution rather than treating that snapshot as a guarantee.

Publish independent GEAR and warehouse profiles with their own baseline/hash
requirements. They cannot be stacked. A combined patch remains pending review;
no combined artifact or acceptance should be advertised.
