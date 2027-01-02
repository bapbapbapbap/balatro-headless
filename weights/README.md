# Model weights

Released as files on the [Releases page](https://github.com/bapbapbapbap/balatro-headless/releases), not in git. MIT, as the rest of this
repository.

| Release | File | What | Checked |
|---|---|---|---|
| `add7-judged-005` | `balatro-bot-add7.pt` | **latest released.** add7 (`v7xs-add7` best.pt): a student of AnteZero v0.2.0, the policy of every save. Gold on all 15 decks at temperature 0: 1,016/15,000 = 6.77%. Played judged-005, C+++ in 4,935 runs ([system card](../docs/system_card_add7.md)) | tensors bit-identical to the checkpoint judged-005 played; plays as it did (system card, section 6) |
| `add7-judged-005` | `balatro-bot-v7xs-jokerless.pt` | v7xs-jokerless best.pt (round 980): PPO from add7 on the Jokerless challenge; plays that challenge in every save | the same |
| `v6g-r660` | `balatro-bot-v6g-r660.pt` | v6g best.pt, round 660: Red Deck, PPO at Gold Stake from v6dt. Gold wins on all 15 decks ([system card](../docs/system_card_v6g.md)) | replays the published Gold routes move for move at temperature 0 |
| `v6g-r660` | `balatro-bot-v6dt.pt` | v6dt best.pt: imitation of Balatro Lab's bot. 273/600 at Red Deck White Stake, temperature 0; the BalatroBench run on the front page | replays its own eval games move for move |

**The teacher of add7 and v7xs-jokerless** is AnteZero by namecallfilter ([namecallfilter/antezero](https://github.com/namecallfilter/antezero),
MIT), release [v0.2.0](https://github.com/namecallfilter/antezero/releases/tag/v0.2.0): model `antezero-v0.2.0.pt`, SHA-256
`ea28506dc6a7016b73e0f921c5fe2f1b25caab34b9e13e49d9aced9d89ffaef8`, simulator at commit `4fe07f771104a811ca8452efd4831b0dbf097e6e`. add7 learned
from its recorded moves only (`reproduce/antezero/`).

Each file holds the network and what is needed to use it (vocabulary, architecture, action set, encoding, reward,
training settings without local paths, repo commit, `Balatro.exe` hash, round and eval); no optimizer state and no
game code. Checksums: `SHA256SUMS` on each release.

add7 and v7xs-jokerless run through the C+++ judge from a checkout of the release's tag (`add7-judged-005` = commit 8437844 =
`cplus3-judge-v1.2`), run limit none:

```bash
python3 tools/cplus3_judge.py --src <game source> --attempt <name> \
  --agent "python3 train/agent_main.py --weights <dir>/balatro-bot-add7.pt --temp 0 --priced --challenge-weights c_jokerless_1=<dir>/balatro-bot-v7xs-jokerless.pt"
```

The step order budgets some turns by wall seconds (`train/savelist.py`), so on other hardware the same weights play a different attempt.

v6g and v6dt:

```bash
python3 train/play.py balatro-bot-v6g-r660.pt --src <game source> --seed 1Q6W3IJ6 --back b_green --stake 8 --temp 0
python3 tools/eval_ladder.py --src <game source> --weights balatro-bot-v6g-r660.pt --back b_green --stake 8 --temp 0 --games 600 --out green.jsonl
```

## The weights archive: every checkpoint and eval file a recorded result was measured on

The releases above are the policies to use. The weights archive (a Zenodo record, MIT, built 2027-01-01) is for checking the record:
every ledger result (`docs/ledger.csv`) is traced to the files it was measured on, and those files are published, so a result can be
checked without our machine.

- `weights/archive/trace.csv`: one row per ledger line. For each result, the checkpoint and eval inputs the record names (with the line that
  names them), the code commit, where each file is published, the evidence that it is the file measured, and whether the result is covered.
- The rules: `weights/archive/COVERAGE.md` (v1), `COVERAGE-v2.md` (v2: a file counts only if something written at measurement time pins
  it) and `COVERAGE-v2.1.md` (the evidence classes; "named, not evidential"). All three are reported.
- Covered, of 242 results: **v1 40; v2 87** (by weakest evidence: hash/round/git/teacher 8, stored eval 11, recomputed 0, path+mtime
  only 68); **v2 with the addendum 87**, the same split. The rest are not covered for a stated reason each (most often: the record names no
  code commit; a save or teacher game, which is the game's and isn't published).
- `weights/archive/files.csv`: the archive's file list, taken from the trace table, nothing added by hand. `tools/build_archive.py` builds the
  zips from it (checkpoints as exports with every tensor checked against the source; local paths removed from every other file) and checks
  every zip member, and every file inside each `.pt`, for identifiers and local paths.
- `weights/archive/recompute.csv`: 389 numbers of the record recomputed from the published per-game eval files by `tools/recompute.py`, all
  matching at the record's precision; unzip the archive's zips into one folder and run `python3 tools/recompute.py --work <folder> --out <file>`.
- Teachers: AnteZero at `4fe07f7` is mirrored in the archive with its model and LICENSE, less `sim/src/data_gen.rs` (generated from the
  game's files; its `gen_data.lua` rebuilds it from your own copy). Balatro Lab is linked at `3e09d47`, not mirrored (its repository holds
  art taken from the game).
- Not in the archive: anything of the game's (saves, training games, teacher recordings).

You need your own copy of Balatro 1.0.1o ([`docs/REPRODUCE.md`](../docs/REPRODUCE.md)). Earlier weights (0.1-1.0,
moe2-pins0, White Stake) are at the tag `archive-2026-11-25` ([`ARCHIVE.md`](../ARCHIVE.md#releases)).
