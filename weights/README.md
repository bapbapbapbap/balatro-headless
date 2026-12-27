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

You need your own copy of Balatro 1.0.1o ([`docs/REPRODUCE.md`](../docs/REPRODUCE.md)). Earlier weights (0.1-1.0,
moe2-pins0, White Stake) are at the tag `archive-2026-11-25` ([`ARCHIVE.md`](../ARCHIVE.md#releases)).
