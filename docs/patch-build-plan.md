# C patch and build pipeline review

Status: approved by the owner and implemented. The first native health-bar
profile and emulator evidence are described in `enemy-hp-trace.md` and
`emulator-testing.md`. This document records the reviewed pipeline contract.

## Reference

Use the architectural separation in `ffta-us-cn/tools/build_native_pinyin.py`,
`engine/recruit_rename/build.py` and `examples/plugin-template/build.py`:
freestanding C, optional assembly bridges, explicit linker placement, original
byte checks and a provenance report. Do not reuse FFTA addresses, native types,
save assumptions or its decomp build-extension schema as a Shining Soul API.

## Files

- `engine/include/patch_types.h`: fixed-width types and compile-time size checks.
- `engine/patch.c`: initial identity-function sample, compiled but not installed
  or called until a real feature and hook have been reviewed.
- `engine/enemy_hp_bridge.s`: native queue replay, ARM/Thumb call adapters and
  explicit C stack alignment after tracing native calling conventions.
- `engine/healthbar_draw.c`: native actor HP lookup and bounded OAM/tile allocation.
- `config/profiles/`: reviewed ROM SHA-256, size, named payload reservations,
  symbol bindings and per-hook original-byte expectations. No guessed profile.
- `config/profile.schema.json`: description of the profile format; the builder
  must independently enforce all required constraints.
- `tools/analyze_rom.py`: explicit input path, cartridge header, hashes,
  padding runs, pointer-run candidates and save-signature candidates. Reports
  must distinguish candidates from verified resource or save structures.
- `tools/build.py`: compile-only, baseline and enabled patch modes, with
  explicit input/profile/output paths. No network or input auto-discovery.
- `tools/bps_patch.py`: deterministic BPS patch for 32 MiB images, complete
  checksums and independent patch application to the original in memory.
- `tests/test_build.py`: synthetic fixture checks for write bounds, overlap,
  hash and original-byte rejection, feature-off identity and BPS round trips.

## Pipeline pseudocode

```text
analyze_rom(explicit_input, external_output):
    read input without mutation
    record SHA-256, SHA-1, CRC32 and byte size
    decode header; check checksum and entry instruction
    scan bounded regions and emit candidate tables, not extracted text/assets

build(mode, explicit_input, reviewed_profile, external_output):
    reject output inside the source project or aliasing any input
    load and validate profile; authenticate full input hash and size
    baseline = read input once
    if mode == baseline:
        publish identical ROM plus provenance report; assert exact equality
        return

    validate every reservation and hook range before invoking compiler
    compile explicit C/ASM sources for ARM7TDMI with no host runtime
    generate linker script from reviewed reservations and symbol bindings
    link ELF and map; fail on unresolved symbols, unapproved sections,
        initialized RAM data, BSS, or payload reservation overflow
    extract named ROM sections; retain ELF, map and disassembly

    collect payload writes and explicit reviewed hook writes
    verify all original bytes against baseline, bounds and disjoint write ranges
    enforce instruction alignment, branch reach and target state per hook
    apply writes to an in-memory copy
    assert every changed byte belongs to an approved write
    validate header policy and output size; never silently repair a header
    encode BPS and apply it independently to baseline; assert exact output match
    write fresh output files; refuse existing output files
    emit hashes of input, profile, sources, tools, payloads and output,
        exact tool versions/flags, symbol addresses and changed ranges

compile_only(explicit_link_address, external_output):
    compile the identity sample and link a bounded synthetic payload
    inspect ELF architecture, sections, symbols and disassembly
    produce no modified ROM and make no gameplay claim
```

## Impact and invariants

All changes belong to this new project. Existing FFTA sources, dependencies,
running processes and NAS files remain untouched. ROMs and generated game
resources stay outside source archives and Git. Padding patterns are only
candidates; injection requires a reviewed reservation with reachability and
reference evidence. No RAM address is allocated without evidence of ownership.

The identity sample proves compilation and linking only. The separate
health-bar profile installs a verified native hook. Absolute numeric bindings
are data symbols, not C function imports: Thumb native functions need explicit
BX shims, since ARM7TDMI does not interwork through an ARM LDR-PC veneer.

## Validation

Synthetic refusal paths, feature-off identity, actual C/ASM compilation and BPS
round trips are tested. All four real ROM baseline profiles were byte-identical.
The health-bar candidate is replayed through cold startup, actual combat,
menus and death; evidence is tied to its exact ROM hash. Save reload, hardware
behavior and multiplayer remain separate, unverified gates.
