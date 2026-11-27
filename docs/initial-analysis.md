# Initial ROM analysis

## Current findings

ROM intake is complete. The user moved the four archives to
`/Users/bhe/projects/ffta_data`, distinct from the older
`/Users/bhe/projects/game/ffta_data`. See `rom-structure.md` for input hashes,
structure findings, repair comparison and baseline selection. The notes below
preserve the original intake plan and access history.

## Initial access history

At setup, no ROM had been opened. The requested source was the user's NAS
`downloads/gam` directory, not an Internet download. Host
`bhe-ds1515.local` resolved to `192.168.1.238` during setup on 2026-11-27.
No NAS share was mounted; SMB and SSH authentication failed. Finder automation
was unavailable. The exact filename, translation edition and base region are
unknown.

## Intake

Access update: the owner mounted the share at `/Volumes/downloads`. Both shell
and Node directory reads returned `Operation not permitted`. ROM intake remains
blocked; the mounted volume has not been read or modified.

1. List matching titles only within the user-requested NAS directory. Record
   archive members before selecting a ROM; distinguish alternate translations,
   revisions and any bundled original explicitly.
2. Record the exact source path, member name, byte size, SHA-256, SHA-1 and CRC32.
   Read or copy the selected file without modifying the NAS source. Keep the
   local input and all generated resource artifacts outside this source project.
3. Decode the cartridge header, validate its checksum and logo, and record the
   entry instruction, title, game code, maker code and revision.

## Static investigation

1. Trace the reset entry and startup to identify initial ARM/Thumb transitions,
   RAM copies and the first reachable initialization routines. Separate decoded
   instructions from possible data.
2. Measure byte distribution, padding and repeated regions. Produce an offset
   map with explicit evidence and confidence for each proposed boundary.
3. Collect aligned in-ROM pointer runs. Validate targets and references before
   calling a run a resource table; a pointer-like word alone is insufficient.
4. Search for save-library signatures and reachable save routines. A string is
   a candidate technology marker, not proof of save size or successful reload.
5. Detect compression candidates, bound every decompression and record consumed
   input and output sizes. Do not identify assets solely by a compression tag.
6. Locate text decoding, character mapping and glyph rendering through call-site
   and data-reference evidence. Do not assume GB2312, Shift-JIS or any native
   token format from the visible language.
7. If an explicitly supplied original is available, compare exact input hashes
   and changed ranges. Do not infer the translation's patches without a baseline.

## Validation and deliverables

Keep hash manifests, offset tables and analysis notes separate from extracted
copyrighted assets. Mark every conclusion as observed, inferred or unverified.
Static analysis, emulator rendering and physical cartridge/save validation are
separate evidence gates. The first report should identify verified structural
regions and the most useful next trace for text and font investigation.
