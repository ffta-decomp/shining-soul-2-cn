# Shining Soul II: Simplified Chinese patches

[Source](https://github.com/ffta-decomp/shining-soul-2-cn). Supply the **PGCG + suni007 Simplified Chinese repair edition** separately. No ROM, extracted asset or generated patch is distributed with the source.

## Features and controls

| Feature | Operation and limits |
| --- | --- |
| Enemy HP bars | Overhead bars follow native HP. |
| Two accessories | The former Soul slot becomes a second ACC slot; both use native property application. Retrieve old equipped souls into the bag. Soul activation is disabled. |
| Soul forging | Weapon in slot 1, slot 2 empty, soul in slot 3. Confirm to consume the soul and add its level to weapon +N, up to +20, without an extra gold fee. |
| Optional Info | Select on Press Start opens; Up/Down or L/R pages and B closes. Shows authors, base credits, features and build identity. |
| Cross-character banks | In the bank, L/R browses created owners and unlocked pages; A picks up/places and B cancels/exits. The center face and 1–8 identify the owner; native 1–5 identifies that owner's page. |

Each character retains an independent bank in the native 64 KiB SAV. Bag-held items can cross owners for deposit; place or cancel a bank-held item before crossing owners. Missing characters are unavailable, and foreign page purchases are blocked. Ordinary saving commits changes; preserve the original SAV.

Negative cases: over-cap or invalid recipes and cancellation must consume nothing. Invalid banks, insufficient capacity and allocation failure must refuse an action; pending unsaved edits must never be discarded to reclaim memory.

![Two accessories](docs/screenshots/gear-accessory-equipped.png)

![Bank owner](docs/screenshots/warehouse-owner-2.png)

[Other layouts and capture provenance](docs/screenshots/README.md). These captures belong to accepted independent builds, not a newly accepted combined build.

## Build

Requirements: Python 3, ARM-capable Clang and `arm-none-eabi-` GNU binutils. Keep inputs/outputs outside this repository; the output directory must not exist.

```sh
python3 tools/build.py --mode patch --rom /path/to/fixed-sc.gba \
  --profile config/profiles/pgcg-suni007-sc-combined.json \
  --output-dir /path/to/new-build

python3 -B -m unittest discover -s tests -v
```

**COMBINED01 includes all features in one patch**, using unified hooks and one build from the original repair ROM. Info is enabled by default; `--disable-info` removes its code, pages and title hooks at build time. Edit credits in `config/info.json`. The first version uses independently authored ASCII lettering, displayed in uppercase.

Clean bank close frees dynamic state; unsaved changes survive until a successful ordinary Save. Persistent additions are 8 B for bank ownership and 8 B for Info; bank state requests 480 B on demand, plus 1200 B per modified foreign owner. Select/Save scratch is 4 KiB and Load scratch is 5408 B, released after use. These figures exclude native heap headers and game UI allocations.

Legacy GEAR05 and warehouse09 profiles remain reproducible for comparison; **do not stack their old BPS files**. Combined acceptance covers one process equipping, transferring bank items, forging and saving, followed by independent battery-only cold loads of both roles.

Input SHA-256: `45ac38bb1bfba779592b5c79ce94982cf7c00fda5b3c5b84735e55c77d6fc989` (32 MiB / AU2J). The builder checks input identity, original instructions, write bounds and BPS replay. Baseline mode preserves the input byte-for-byte.

## Development and validation

- [V4 hack assessment (2026-11-28, Chinese)](docs/hackrom-v4-assessment-2026-11-28.md)
- [Six reference hack targets: native structures, bytes and reproduction](docs/hack-research.md)
- [Code, addresses and memory lifetime](docs/implementation-handoff.md)
- [ROM layout and repair-edition differences](docs/rom-structure.md)
- [Acceptance steps, negative cases and limits](docs/emulator-testing.md)
- [Info controls and adapter](docs/title-info-analysis.md)
- [Distribution boundary](docs/distribution.md)

Host tests, native emulator save/cold-load checks and physical hardware results remain distinct. Every equipment-effect combination, map, boss, multiplayer and cartridge is not fully validated. Only six generated test SAVs and five selected screenshots have explicit publication authorization, with manifests. Test copies; keep all other ROMs, fonts, tiles, states and dumps outside Git.
