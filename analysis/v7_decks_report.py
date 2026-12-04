"""The v7 deck generalization test, scored as registered (docs/hypotheses-v7.md, 2026-12-02 09:22 section).
Claude's; the framing is chud's.

    python3 analysis/v7_decks_report.py <eval folder> [arm]

The folder holds tools/eval_ladder.py outputs named v7<arm>_<deck>.jsonl (seed set v7-decks, Gold, temperature 0,
1,000 seeds per deck). Per deck: the student's Gold win rate (Wilson 95%) and r = student / teacher, the teacher
being AnteZero v0.2.0's published Gold table (README at tag v0.2.0; whole percents as published), r's interval =
the Wilson interval over the teacher's rate held fixed. r_ref = the pooled Blue/Green/Yellow ratio on this seed set
(student's pooled rate over the mean of the three published rates; equal games per deck). A deck NEEDS TEACHER DATA
if r's interval lies entirely below r_ref; UNRESOLVED if it covers both r_ref and r_ref / 2 (more eval games, not
teacher games); otherwise OK. Also scores chud's C1 (Black lowest of the 15), C2 (Blue highest) and Claude's S5
(at most 4 of the 12 new decks need data).
"""
import json, math, os, sys

TEACHER = {  # AnteZero v0.2.0 README, Gold column, percent
    "b_blue": 24, "b_yellow": 21, "b_zodiac": 17, "b_magic": 15, "b_green": 13, "b_red": 12, "b_ghost": 12,
    "b_checkered": 12, "b_abandoned": 11, "b_nebula": 10, "b_erratic": 10, "b_anaglyph": 8, "b_plasma": 6,
    "b_painted": 5, "b_black": 3}
REF = ["b_blue", "b_green", "b_yellow"]


def wilson(w, n, z=1.96):
    p = w / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def load(folder, arm, deck):
    path = os.path.join(folder, f"v7{arm}_{deck}.jsonl")
    if not os.path.exists(path):
        return None
    recs = [json.loads(l) for l in open(path) if l.strip()]
    head = recs[0].get("run", {}) if recs else {}
    assert head.get("seed_set") == "v7-decks" and head.get("stake") == 8 and head.get("temp") == 0, (path, head)
    return {r["seed"]: bool(r["won"]) for r in recs if "seed" in r and not r.get("error")}


def main():
    folder, arm = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "xs")
    res = {d: load(folder, arm, d) for d in TEACHER}
    done = {d: g for d, g in res.items() if g}
    missing = [d for d in TEACHER if d not in done]
    if any(d not in done for d in REF):
        raise SystemExit("Blue, Green and Yellow are needed for r_ref; missing: " + ", ".join(missing))
    ref_w = sum(sum(done[d].values()) for d in REF)
    ref_n = sum(len(done[d]) for d in REF)
    t_ref = sum(TEACHER[d] for d in REF) / len(REF) / 100
    r_ref = (ref_w / ref_n) / t_ref
    print(f"v7{arm}, seed set v7-decks, Gold, t0. Decks done: {len(done)}/15"
          + (f" (missing: {', '.join(missing)})" if missing else ""))
    print(f"r_ref (Blue+Green+Yellow): student {ref_w}/{ref_n} = {100 * ref_w / ref_n:.2f}% over teacher "
          f"{100 * t_ref:.2f}% = {r_ref:.3f};  r_ref/2 = {r_ref / 2:.3f}")
    print(f"{'deck':12s} {'wins':>9s} {'rate [95%]':>22s} {'teacher':>7s} {'r [95%]':>22s}  verdict")
    rows = []
    for d in sorted(done, key=lambda d: -sum(done[d].values()) / len(done[d])):
        w, n = sum(done[d].values()), len(done[d])
        lo, hi = wilson(w, n)
        t = TEACHER[d] / 100
        r, rlo, rhi = (w / n) / t, lo / t, hi / t
        if d in REF:
            v = "reference"
        elif rhi < r_ref:
            v = "NEEDS TEACHER DATA"
        elif rlo <= r_ref / 2 and rhi >= r_ref:
            v = "unresolved (more eval games)"
        else:
            v = "ok"
        rows.append((d, w / n, v))
        print(f"{d[2:]:12s} {w:4d}/{n:<4d} {100 * w / n:6.2f}% [{100 * lo:5.2f}, {100 * hi:5.2f}] {TEACHER[d]:6d}% "
              f"{r:6.3f} [{rlo:6.3f}, {rhi:6.3f}]  {v}")
    if not missing:
        lo_d = min(rows, key=lambda x: x[1])[0]
        hi_d = max(rows, key=lambda x: x[1])[0]
        need = [d for d, _, v in rows if v == "NEEDS TEACHER DATA"]
        print(f"C1 (chud: Black lowest): lowest is {lo_d[2:]} -> {'HIT' if lo_d == 'b_black' else 'MISS'}")
        print(f"C2 (chud: Blue highest): highest is {hi_d[2:]} -> {'HIT' if hi_d == 'b_blue' else 'MISS'}")
        print(f"S5 (Claude: at most 4 of 12 new decks need data): {len(need)} -> "
              f"{'HIT' if len(need) <= 4 else 'MISS'}" + (f"  ({', '.join(d[2:] for d in need)})" if need else ""))


if __name__ == "__main__":
    main()
