"""Measures a set of saves (tools/play_saves.py) for an experiment (docs/experiments.md): every save is replayed whole on a new
profile by tools/measure_save.py, then one JSON line says what a save takes, in runs and in hours of play.

  python3 tools/measure_saves.py --src ~/balatro/local/source --dir saves/base --name base --saves 36 [--workers 12]

finished: all the saves are there and the game's own record has Completionist+ on every one (or each holds --last-run
runs). low95 and high95 are the 95% interval of the mean. Hours are play with this many saves going side by side on one
machine, so they compare only with a set played the same way; runs compare with any.

--past-cplus N: the saves were played on N runs past Completionist+ (play_saves.py --start-from); also reports the Gold stickers
they earned there. --against DIR NAME: a second such set from the same saves with the same seeds, measured too and compared save
by save under "paired".

Always reported under "challenges" (play_save.py --challenge-runs): challenges won per save by the game's own record, runs per
challenge won, each challenge's runs and wins, and the challenges no save won.
"""
import argparse
import json
import math
import os
import statistics as st
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "train"))
import saves  # noqa: E402
from play_saves import paths  # noqa: E402


def spread(v, digits):
    sd = st.stdev(v) if len(v) > 1 else 0.0
    half = 1.96 * sd / math.sqrt(len(v))
    out = {"mean": st.mean(v), "median": st.median(v), "least": min(v), "most": max(v), "sd": sd,
           "low95": st.mean(v) - half, "high95": st.mean(v) + half}
    return {k: round(x, digits) for k, x in out.items()}


def past_cplus(runs, every=100):
    """What a save earned past Completionist+: jokers with a Gold sticker at it and after every `every` runs, from the list itself."""
    cplus = saves.cplus_run(runs)
    held, curve = set(), []
    for i, r in enumerate(runs, 1):
        if r["stake"] == saves.GOLD and r["progress"]["won"]:
            held |= set(r.get("jokers_held") or [])
        if i >= cplus and (i - cplus) % every == 0:
            curve.append(len(held))
    after = runs[cplus:]
    return {"runs": len(after), "won": sum(bool(r["progress"]["won"]) for r in after), "at_cplus": curve[0], "at_end": len(held),
            "curve": curve, "hours": sum(r.get("seconds") or 0 for r in after) / 3600}


def combine_past(each, every=100):
    runs = sum(p["runs"] for p in each)
    new = [p["at_end"] - p["at_cplus"] for p in each]
    return {"runs_per_save": round(runs / len(each), 1), "stickers_at_cplus": spread([p["at_cplus"] for p in each], 1),
            "stickers_at_end": spread([p["at_end"] for p in each], 1), "new_stickers": spread(new, 1),
            "new_per_100_runs": round(100 * sum(new) / max(runs, 1), 2), "won": round(sum(p["won"] for p in each) / max(runs, 1), 4),
            "hours_per_save": round(sum(p["hours"] for p in each) / len(each), 3),
            f"mean_after_every_{every}_runs": [round(st.mean(c), 1) for c in zip(*(p["curve"] for p in each))]}


def paired(past, other):
    """Save by save, this set against another played on from the same saves with the same seeds."""
    new = [p["at_end"] - p["at_cplus"] for p in past]
    new2 = [p["at_end"] - p["at_cplus"] for p in other]
    won = [100 * (p["won"] / max(p["runs"], 1) - q["won"] / max(q["runs"], 1)) for p, q in zip(past, other)]
    return {"saves": len(past), "extra_new_stickers": spread([x - y for x, y in zip(new, new2)], 2),
            "times_as_many": round(sum(new) / max(sum(new2), 1), 3), "win_rate_change_points": spread(won, 2)}


FEATS = ("j_brainstorm", "j_hit_the_road", "j_seeing_double", "j_ticket")     # chud's prediction, docs/hypotheses-v7.md 2026-12-18


def unlocks_past(runs, m):
    """The jokers locked at Completionist+ and the run past it at which each unlocked (None: still locked), from the replay (m:
    measure_save.py's result, whose unlocked_in counts from run 1)."""
    cplus = saves.cplus_run(runs)
    return {j: (r - cplus if r else None) for j, r in m["unlocked_in"].items()
            if j in set(m["locked"]) or (r and r > cplus)}


def combine_unlocks(each, by=300):
    """Over the saves: locked at C+, unlocked past it, and per joker in how many saves it was locked, unlocked, and unlocked by run `by`."""
    jokers = sorted({j for u in each for j in u})
    per = {j: {"locked_at_cplus": sum(j in u for u in each), "unlocked": sum(u.get(j) is not None for u in each),
               f"by_{by}": sum(u.get(j) is not None and u[j] <= by for u in each),
               "still_locked": sum(j in u and u[j] is None for u in each)} for j in jokers}
    events = sum(v["unlocked"] for v in per.values())
    return {"locked_at_cplus": spread([len(u) for u in each], 2), "unlocked": spread([sum(v is not None for v in u.values()) for u in each], 2),
            "still_locked": spread([sum(v is None for v in u.values()) for u in each], 2), "by_joker": per,
            "saves_all_unlocked": sum(all(v is not None for v in u.values()) for u in each), "events": events,
            "events_not_feats": events - sum(per[j]["unlocked"] for j in FEATS if j in per),
            f"feats_missed_by_{by}": sum(per[j]["locked_at_cplus"] - per[j][f"by_{by}"] for j in FEATS if j in per)}


def combine_challenges(lists, each):
    """Challenges over the saves (play_save.py --challenge-runs): won per save by the game's own record, runs per challenge
    won, per challenge its runs, wins and the saves that won it, and the challenges no save won. record_agrees: every save's
    record holds exactly the challenges its run list shows won."""
    ids = sorted({c for m in each for c in m["challenge_ids"]})
    played = [[r for r in runs if r.get("challenge")] for runs in lists]
    done = [set(m["challenges_done"]) for m in each]
    runs, won = sum(len(p) for p in played), sum(bool(r["progress"]["won"]) for p in played for r in p)
    per = {c: {"runs": sum(r["challenge"] == c for p in played for r in p),
               "won": sum(r["challenge"] == c and bool(r["progress"]["won"]) for p in played for r in p),
               "saves_won": sum(c in d for d in done)} for c in ids}
    return {"won_per_save": spread([len(d) for d in done], 2), "runs": runs, "won": won,
            "runs_per_save": round(runs / len(lists), 1), "runs_per_win": round(runs / won, 2) if won else None,
            "saves_all_won": sum(len(d) == len(ids) for d in done), "by_challenge": per,
            "won_by_no_save": [c for c in ids if not per[c]["saves_won"]],
            "record_agrees": all({r["challenge"] for r in p if r["progress"]["won"]} == d for p, d in zip(played, done)),
            "hours": round(sum(r.get("seconds") or 0 for p in played for r in p) / 3600, 3)}


def combine(each, n, last_run=0):
    """each: measure_save.py's results, one per save."""
    stakes = sorted({s for m in each for s in m["by_stake"]}, key=int)
    by_stake = {}
    for s in stakes:
        k, w = (sum(m["by_stake"].get(s, {}).get(x, 0) for m in each) for x in ("runs", "won"))
        by_stake[s] = {"runs_per_save": round(k / len(each), 1), "won": round(w / k, 4)}
    runs = sum(m["runs"] for m in each)
    high = sum(m["by_stake"].get(s, {}).get("runs", 0) for m in each for s in ("6", "7", "8"))
    done = sum(m["completionist_plus"] for m in each)
    return {"finished": len(each) == n and (done == n or bool(last_run and all(m["runs"] >= last_run for m in each))),
            "saves": len(each), "completionist_plus": done, "runs": runs, "hours": round(sum(m["hours"] for m in each), 3),
            "runs_per_save": spread([m["runs"] for m in each], 1), "hours_per_save": spread([m["hours"] for m in each], 3),
            "share_purple_up": round(high / runs, 3), "by_stake": by_stake,
            "jokers_gold_per_save": round(st.mean(m["jokers_gold"] for m in each), 1),
            "mismatches": sum(m["mismatches"] for m in each), "unselectable": sum(m["unselectable"] for m in each)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--saves", type=int, required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--last-run", type=int, default=0)
    ap.add_argument("--past-cplus", type=int, default=0, help="the saves were played on this many runs past Completionist+: "
                    "also what they earned there")
    ap.add_argument("--against", nargs=2, metavar=("DIR", "NAME"), help="with --past-cplus: a second set played on from the same "
                    "saves with the same seeds; reported beside this one, save by save")
    a = ap.parse_args()
    if a.against and not a.past_cplus:
        raise SystemExit("--against goes with --past-cplus")

    def one(path):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "measure_save.py"), "--src", a.src, "--save", path],
                           capture_output=True, text=True)
        if p.returncode:
            raise SystemExit(f"{path}: {p.stderr[-2000:]}")
        m = json.loads(p.stdout.strip().split("\n")[-1])
        print(f"{os.path.basename(path)}: {m['runs']} runs, {m['hours']:.2f} h, Gold on {m['decks_gold']} decks, "
              f"{m['mismatches']} mismatches", flush=True)
        return m

    def measure(folder, name):
        files = [p for p in paths(folder, name, a.saves) if os.path.exists(p)]
        if not files:
            raise SystemExit(f"no saves named {name} in {folder}")
        with ThreadPoolExecutor(a.workers) as pool:
            each = list(pool.map(one, files))
        got = combine(each, a.saves, a.last_run)
        lists = [saves.read(p) for p in files]
        got["challenges"] = combine_challenges(lists, each)
        past = []
        if a.past_cplus:
            past = [past_cplus(r) for r in lists]
            got["past_cplus"] = combine_past(past)
            got["unlocks"] = combine_unlocks([unlocks_past(r, m) for r, m in zip(lists, each)])
            got["finished"] = got["finished"] and all(p["runs"] >= a.past_cplus or p["at_end"] == 150 for p in past)
        return got, past

    out, past = measure(a.dir, a.name)
    if a.against:
        other, past2 = measure(*a.against)
        out["against"] = other
        out["finished"] = out["finished"] and other["finished"] and len(past) == len(past2)
        out["paired"] = paired(past, past2)
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
