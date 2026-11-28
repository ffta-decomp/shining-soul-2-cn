# Generated battery test fixtures

The owner explicitly authorized public distribution of these generated test
SAVs on 2026-11-28. They contain controlled test characters, not imported user progress.
Each fixture directory records its exact ROM/core identity, generation steps,
RAM injection boundary where applicable, native save writer, fresh-process
battery reload and expected item records.

Use a copy of each SAV with the matching profile. The warehouse-browser profile retains the original 64 KiB save layout and is
independent of the combined equipment patch. Start from a fresh emulator process
with a battery copy; old emulator memory snapshots do not include the enlarged
character allocation. Emulator states are not battery saves.

ROMs, fonts, extracted text, screenshots, emulator states and memory dumps are
not included. Runtime captures and detailed private audit artifacts remain in
the external analysis directory. Only the exact SAV paths allowlisted in
`.gitignore` may be committed.
