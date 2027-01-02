# Coverage rule v2 (addendum, 2027-01-01)

chud's decision of 2027-01-01, after the first trace table (rule v1, `COVERAGE.md`, 40 of 242 outcome rows
covered). Rule v1 stays as written and its count stays 40; every report gives both counts from now on. Written by
Claude from chud's decision, before the v2 table was built.

## What changes

**1. Named by something written at measurement time.** Under v1 a file or commit counted only if the record's
text named it. Under v2 it also counts if something written **when the measurement was made** pins it:
- a run's `provenance.json` commit, or the commit a checkpoint carries inside it (a file written by the run itself);
- an eval file's header, or a result file (`result.json`), with a hash, commit or round;
- a log line with a hash or round (`[eval 240] {...}` in a run's `train.log`; `"iteration": 1042` on every line of
  a paired-run file).

**2. A path alone does not count.** `runs/v7xs/best.pt` names whatever sits there now, and best.pt gets overwritten:
the record gives v4b's best.pt as round 240, and the file there is round 1840. A path counts only where
- the file's round (its `iteration`) is the round the measurement gives (class **round**), or its hash is the hash
  the record gives (class **hash**); or
- the file's modification time is no later than the moment the result was written into the record (the ledger's
  `outcome_date`; for a result scored by an experiment form, which has none, the modification time of its
  `result.json`, the result itself), so it can't have been overwritten since (class **path+mtime**). A file written after that is
  **unpinned**, whatever its path.
A file that was moved (into `balatro-work/archive/`) counts under the same test.

**3. Teachers.** A teacher's policy counts as published when the repo pins it by commit or hash: Balatro Lab at
commit `3e09d47` (`reproduce/balatro_lab/README.md`), AnteZero at commit `4fe07f7` with model sha256 `ea28506d…`
(`reproduce/antezero/README.md`). Mirroring the pinned files in the release is a separate step that needs chud's go.

**4. Per-seed eval files stay in, moves included** (`wins/` already publishes moves). Saves, training `games/` and
teacher recordings are still game files, out of the archive.

## What the table records
For every v2 match, the evidence: which file pins it, and which line or field (the `v2_evidence` column), with its
class: hash, round, git (in the public repo), release (same tensors as a public release file), teacher pin, or
path+mtime. The report says how many v2 matches rest on path+mtime rather than a hash or round.
