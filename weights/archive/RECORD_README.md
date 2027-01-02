# balatro-headless: weights and eval files for checking the recorded results

This record exists so that someone who is not us can check the results the project records, without our machine.
Every result is a row of the project's ledger (`docs/ledger.csv` in https://github.com/bapbapbapbap/balatro-headless).
`trace.csv` here has one row for each ledger line. For each result it gives the files the record says it was
measured on (checkpoint and eval inputs, with the line of the record that names them), the code commit, whether each
file is published and where, and whether the result is **covered**: everything needed to check it is public.

Nothing was added by hand. The files in the zips are exactly the `files.csv` lines marked `archive: ...`, and
`files.csv` comes out of `trace.csv` (`tools/trace_table.py check`). The zips were built by `tools/build_archive.py`.

## The rules (v1, v2, v2 with its addendum), all reported
- `COVERAGE.md` (rule v1): a file counts as named if the record names it.
- `COVERAGE-v2.md` (rule v2, the stricter one about files, the one this record is built to): a file counts as named
  only if something written at measurement time pins it (its round, its hash, a log line, the commit inside it), or
  its modification time shows it wasn't overwritten after the result. The `v2_evidence` column says which, file by
  file, with the line or field it rests on.
- `COVERAGE-v2.1.md` (addendum, 2027-01-01): the evidence classes and "named, not evidential". `v2_class` gives each
  covered result's weakest link: hash/round/git/teacher; stored eval (the checkpoint's own stored eval equals the eval
  its run logged at its round; for the imitation runs that log sits beside the checkpoint, so the check doesn't catch
  both being replaced together); recomputed (every number the record reports from a per-game file recomputes from its
  lines at the record's precision, `recompute.csv`, by `tools/recompute.py`); or path+mtime only. `v21_class` is the
  same with named files that hold none of the result's numbers left out, where the addendum allows it.

## How to check a result
1. Find its row in `trace.csv` (by ledger row `n`, or by id and section).
2. `v2_published` says where each file is: a zip below, the repo at a commit, a GitHub release, or a teacher's commit.
3. Each zip's `MANIFEST.md` gives every file's sha256 before and after publishing and the rows it serves;
   `SHA256SUMS` in each zip and in this zip cover the bytes.
4. The code: `v2_code_commit` names the commit in the repo. Checkpoints load with `torch.load(path, weights_only=True)`
   (see the repo's `train/play.py`); eval files are one JSON line per game, with the moves, so each game replays.

## What was changed in publishing
- Checkpoints are published as exports (`train/export_weights.py`): the network's tensors bit-identical to the
  checkpoint the result was measured on (the build compares every tensor, and `MANIFEST.md` gives the tensor sha256),
  with the optimizer and training state dropped and local paths removed from the settings. A file keeps the path
  the record names (`runs/v6/best.pt`).
- In every other file, each absolute path on our machine is rewritten: into the work folder as `balatro-work/...`,
  into a repo checkout as `<repo>/...`. Nothing else changes; every line is kept.

## What is not here, and why
- Nothing of the game's: no game files, saves of the game, training games recorded in the game or teacher
  recordings. They are in `files.csv` as `not published: <reason>`, and the results that need them are not covered.
- Teachers. Balatro Lab (MIT, Ihor Kvasha) at https://github.com/KvashaIhor/balatro-lab, commit
  `3e09d47ec3fac9c2b65a7f7003348cebd50949d2`: linked, not mirrored, because that repository also holds art taken from
  the game. AnteZero (MIT, namecallfilter) at https://github.com/namecallfilter/antezero, commit
  `4fe07f771104a811ca8452efd4831b0dbf097e6e`, with its model `antezero-v0.2.0.pt` (sha256
  `ea28506dc6a7016b73e0f921c5fe2f1b25caab34b9e13e49d9aced9d89ffaef8`): mirrored in `teacher-antezero.zip` with its
  LICENSE, all but `sim/src/data_gen.rs`, a table generated from the game's own files, which its `gen_data.lua`
  rebuilds from your own copy of the game (the zip's `CREDIT.md` says how). Both are credited as the teachers they were.
- Files already public (in the repo at a commit, in a GitHub release with the same tensors) are cited, not copied.

## The zips

{{ZIPS}}

MIT License, Copyright (c) 2026 chud (bapbapbapbap). Teachers' work remains under their own licenses.
