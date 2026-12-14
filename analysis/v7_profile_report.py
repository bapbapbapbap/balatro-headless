"""The save-profile test, scored as registered (docs/hypotheses-v7.md, 2026-12-13 23:35 section). Claude's.

    python3 analysis/v7_profile_report.py <balatro-work>

Reads saves/cplus1_profile.json (the read), v7_profile/add7_<deck>.jsonl (add7 at Gold on the save's end profile) and
v7_add7/add7_<deck>.jsonl (the same weights and seeds, fully unlocked, 12-06). Paired differences profile - unlocked
per deck and pooled: a seed dropped from both sides if either errored; mean of per-game differences +- 1.96 SE.
Scores L1-L3. Works on partial folders.
"""
import json
import math
import os
import sys

DECKS = ["b_magic", "b_red", "b_ghost", "b_checkered", "b_nebula", "b_plasma", "b_black", "b_blue", "b_green",
         "b_yellow", "b_zodiac", "b_abandoned", "b_erratic", "b_anaglyph", "b_painted"]


def load(path, profile):
    if not os.path.exists(path):
        return None
    recs = [json.loads(l) for l in open(path) if l.strip()]
    head = recs[0].get("run", {}) if recs else {}
    assert head.get("seed_set") == "v7-add7" and head.get("stake") == 8 and head.get("temp") == 0, (path, head)
    assert bool(head.get("profile")) == profile, (path, head.get("profile"))
    out = {r["seed"]: bool(r["won"]) for r in recs if "seed" in r and not r.get("error")}
    return out if len(out) >= 990 else None


def diff(pairs):
    d = [a - b for a, b in pairs]
    n = len(d); m = sum(d) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) if n > 1 else 0
    return 100 * m, 100 * (m - 1.96 * sd / math.sqrt(n)), 100 * (m + 1.96 * sd / math.sqrt(n)), n


def main():
    wk = sys.argv[1]
    prof = json.load(open(os.path.join(wk, "saves", "cplus1_profile.json")))
    nj = len(prof["locked"].get("Joker", []))
    print(f"profile read: locked by set {prof['locked_counts']}")
    print(f"  jokers: {len(prof['jokers_gold'])} Gold, {nj} locked, {len(prof['jokers_no_gold_unlocked'])} unlocked "
          f"without Gold")
    print(f"L1 (at least 10 jokers still locked): {'HIT' if nj >= 10 else 'MISS'} ({nj})\n")
    allp, per = [], {}
    print(f"{'deck':<12}{'unlocked':>10}{'profile':>10}   profile - unlocked, pts [95%]")
    for d in DECKS:
        p = load(os.path.join(wk, "v7_profile", f"add7_{d}.jsonl"), True)
        u = load(os.path.join(wk, "v7_add7", f"add7_{d}.jsonl"), False)
        if p is None or u is None:
            print(f"{d:<12}  (incomplete)")
            continue
        pairs = [(int(p[s]), int(u[s])) for s in p if s in u]
        allp += pairs
        m, lo, hi, n = diff(pairs)
        per[d] = m
        print(f"{d:<12}{sum(b for _, b in pairs):>10}{sum(a for a, _ in pairs):>10}   {m:+.2f} [{lo:+.2f}, {hi:+.2f}]  n={n}")
    if len(per) < len(DECKS):
        print("\nnot every deck is complete: L2 and L3 not scored")
        return
    m, lo, hi, n = diff(allp)
    print(f"\nALL: {m:+.2f} pts [{lo:+.2f}, {hi:+.2f}], {n:,} paired games")
    print(f"L2 (pooled interval entirely below 0): {'HIT' if hi < 0 else 'MISS'}")
    l3 = per["b_black"] < m and per["b_plasma"] < m
    print(f"L3 (Black and Plasma each below the pooled): {'HIT' if l3 else 'MISS'} "
          f"(Black {per['b_black']:+.2f}, Plasma {per['b_plasma']:+.2f}, pooled {m:+.2f})")


if __name__ == "__main__":
    main()
