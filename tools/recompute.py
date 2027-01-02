"""Recomputes, from the per-game lines of the published eval files, the numbers the record reports, and compares them at
the record's own precision (weights/archive/COVERAGE-v2.1.md). Each claim below is one number of the record: where
the record says it (doc and line), which files it is computed from, how, and the record's text for it. A file whose
claims all match is "recomputed"; a mismatch is listed with both numbers and does not uncover anything.

  python3 tools/recompute.py --work ~/balatro-work       writes weights/archive/recompute.csv, prints the summary
  python3 tools/recompute.py --work DIR --out FILE        DIR: the weights archive's zips unzipped into one folder

Statistics are the ones the record's tools use: Wilson 95% intervals (tools/eval_ladder.py), McNemar z on the seeds
won by only one side ((a - b) / sqrt(a + b)), paired means +- 1.96 standard errors. Where the record ran a scorer of the
repo, that scorer runs here: analysis/score_paired.py (tag archive-2026-11-25), tools/rehearsal_test.py totals(),
tools/counts_test.py results(). Logs without per-game lines aren't recomputed (their class stays). Saves and teacher
games aren't published, so what is measured on them isn't recomputed here.
"""
import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "weights", "archive", "recompute.csv")
WORK = None
_cache = {}


# ---------------------------------------------------------------- reading
def path(rel):
    for p in (rel, "archive/" + rel):
        if os.path.exists(os.path.join(WORK, p)):
            return os.path.join(WORK, p)
    raise FileNotFoundError(rel)


def lines(rel):
    if rel not in _cache:
        _cache[rel] = [json.loads(x) for x in open(path(rel), encoding="utf-8") if x.strip()]
    return _cache[rel]


def games(rel, seeds=None):
    """The games of a file; with seeds=N only those on the first N eval seeds (common.eval_seeds). Files are written in
    finishing order, so a file later extended past N is cut by its seeds, not its first N lines."""
    g = [r for r in lines(rel) if "seed" in r and not r.get("error")]
    if seeds:
        sys.path.insert(0, os.path.join(ROOT, "train"))
        from common import eval_seeds
        keep = set(eval_seeds(seeds))
        g = [r for r in g if r["seed"] in keep]
        assert len(g) == seeds, f"{rel}: {len(g)} games on the first {seeds} eval seeds"
    return g


# ---------------------------------------------------------------- statistics
def wins(g):
    return sum(bool(x["won"]) for x in g)


def pct(k, n):
    return 100 * k / n


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * max(0.0, c - h), 100 * min(1.0, c + h)


def mean(g, f):
    return sum(x[f] for x in g) / len(g)


def losses(g, a):
    return sum(1 for x in g if not x["won"] and x["ante"] == a)


def only(a, b):
    """(seeds won only in a, only in b) over the seeds of both."""
    B = {x["seed"]: x for x in b}
    pairs = [(x, B[x["seed"]]) for x in a if x["seed"] in B]
    return sum(x["won"] and not y["won"] for x, y in pairs), sum(y["won"] and not x["won"] for x, y in pairs)


def mcnemar(a, b):
    x, y = only(a, b)
    return (x - y) / math.sqrt(x + y)


def both(a, b):
    B = {x["seed"]: x for x in b}
    return sum(x["won"] and B[x["seed"]]["won"] for x in a if x["seed"] in B)


def paired_diff(a, b, f):
    B = {x["seed"]: x for x in b}
    d = [x[f] - B[x["seed"]][f] for x in a if x["seed"] in B]
    m = sum(d) / len(d)
    sd = math.sqrt(sum((v - m) ** 2 for v in d) / (len(d) - 1))
    return m, m / (sd / math.sqrt(len(d))), sum(v > 0 for v in d), sum(v < 0 for v in d), sum(v == 0 for v in d)


# ---------------------------------------------------------------- the claims
CLAIMS = []


def claim(doc, line, files, what, recorded, fn):
    CLAIMS.append({"doc": doc, "line": line, "files": files, "what": what, "recorded": recorded, "fn": fn})


def v6(line, files, what, recorded, fn):
    claim("docs/hypotheses-v6.md", line, files, what, recorded, fn)


def build_claims():
    # ---- moe2 C1-C5 (docs/hypotheses-moe2.md L383-390), the repo's scorer at the tag the section used
    sp = {}

    def score_paired():
        if not sp:
            src = subprocess.run(["git", "-C", ROOT, "show", "archive-2026-11-25:analysis/score_paired.py"],
                                 capture_output=True, text=True, check=True).stdout
            # the C2 line printed at full precision, so its interval isn't rounded twice (1.081 - 0.146 from printouts)
            src = src.replace("{d.mean():+.3f} (95% CI ±{ci(d):.3f})", "{d.mean():+.6f} (95% CI ±{ci(d):.6f})")
            import tempfile
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
                f.write(src)
            out = subprocess.run([sys.executable, f.name, path("paired_moe2.jsonl"), "--seed-tag", "paired-v1", "--n",
                                  "2000"], capture_output=True, text=True, check=True).stdout
            os.unlink(f.name)
            parts = out.split("## C1-C5")
            for key, part in (("all", parts[1]), ("200", parts[2])):
                sp[key] = {
                    "c1": re.search(r"C1: (\d) of 6", part)[1],
                    "c2": re.search(r"C2: expert mean - no handoff ([+-][\d.]+) \(95% CI ±([\d.]+)\)", part).groups(),
                    "c3": re.search(r"C3: best (.+?) ([\d.]+) - worst (.+?) ([\d.]+) = ([\d.]+) \(paired ±([\d.]+)\)", part).groups(),
                    "c4": re.search(r"C4: router - expert mean ([+-][\d.]+) \(±([\d.]+)\)", part).groups(),
                    "c5": re.search(r"C5: Full House is #(\d) of 6", part)[1],
                    "reached": re.search(r"(\d+) of (\d+) seeds reached it", part)[1],
                    "pair": re.search(r"C1 Pair +own +([\d.]+)% +best other +([\d.]+)%", part).groups(),
                }
        return sp
    M = ("docs/hypotheses-moe2.md", ["paired_moe2.jsonl"])
    claim(M[0], 383, M[1], "seeds reaching the handoff at ante 4, all", "1,368", lambda: score_paired()["all"]["reached"])
    claim(M[0], 383, M[1], "seeds reaching the handoff at ante 4, first 200", "129", lambda: score_paired()["200"]["reached"])
    for k, lab in (("all", "all 2,000"), ("200", "first 200")):
        claim(M[0], 386, M[1], f"C1 experts leading their own hand, {lab}", {"all": "2", "200": "1"}[k],
              lambda k=k: score_paired()[k]["c1"])
        claim(M[0], 387, M[1], f"C2 handoff - no handoff, {lab}", {"all": "+1.08", "200": "+1.40"}[k],
              lambda k=k: float(score_paired()[k]["c2"][0]))
        claim(M[0], 389, M[1], f"C4 router - expert mean, {lab}", {"all": "+0.02", "200": "-0.06"}[k],
              lambda k=k: float(score_paired()[k]["c4"][0]))
        claim(M[0], 389, M[1], f"C4 interval half-width, {lab}", {"all": "0.11", "200": "0.40"}[k],
              lambda k=k: float(score_paired()[k]["c4"][1]))
        claim(M[0], 388, M[1], f"C3 best - worst expert, {lab}", {"all": "0.24", "200": "0.65"}[k],
              lambda k=k: float(score_paired()[k]["c3"][4]))
        claim(M[0], 388, M[1], f"C3 interval half-width, {lab}", {"all": "0.17", "200": "0.53"}[k],
              lambda k=k: float(score_paired()[k]["c3"][5]))
        claim(M[0], 390, M[1], f"C5 Full House's place by blinds, {lab}", {"all": "5", "200": "6"}[k],
              lambda k=k: score_paired()[k]["c5"])
    c2 = lambda: [float(score_paired()["all"]["c2"][0]) + s * float(score_paired()["all"]["c2"][1]) for s in (-1, 1)]
    claim(M[0], 387, M[1], "C2 95% interval low, all", "0.94", lambda: c2()[0])
    claim(M[0], 387, M[1], "C2 95% interval high, all", "1.23", lambda: c2()[1])
    claim(M[0], 387, M[1], "C2 interval half-width, first 200", "0.46", lambda: float(score_paired()["200"]["c2"][1]))
    claim(M[0], 388, M[1], "C3 best expert (Straight) blinds, all", "16.21", lambda: float(score_paired()["all"]["c3"][1]))
    claim(M[0], 388, M[1], "C3 worst expert (Pair) blinds, all", "15.97", lambda: float(score_paired()["all"]["c3"][3]))
    claim(M[0], 392, M[1], "C1 Pair's own-hand share, all", "5.75", lambda: float(score_paired()["all"]["pair"][0]))
    claim(M[0], 392, M[1], "C1 best other's Pair share, all", "5.38", lambda: float(score_paired()["all"]["pair"][1]))

    # ---- test P (L346-349): Balatro Lab's bot on the teacher seeds
    L = ["lab_on_teach600.jsonl"]
    v6(346, L, "Lab bot wins of 600", "436", lambda: wins(games(L[0])))
    v6(346, L, "Lab bot win rate %", "72.7", lambda: pct(wins(games(L[0])), len(games(L[0]))))

    # ---- test K (L354-361): arms of ablate_k.jsonl, each on seeds 0-299
    K = ["ablate_k.jsonl"]
    arm = lambda a: [r for r in games(K[0]) if r.get("arm") == a]
    for a, won, s in (("search", "214", "46"), ("power1", "162", "188"), ("draws1", "200", "111"), ("bonuses", "29", "283")):
        v6(358 + ["search", "power1", "draws1", "bonuses"].index(a), K, f"arm {a}: wins of 300", won,
           lambda a=a: wins(arm(a)))
        v6(358 + ["search", "power1", "draws1", "bonuses"].index(a), K, f"arm {a}: seconds a game", s,
           lambda a=a: mean(arm(a), "seconds"))

    # ---- step 1 (L456-458)
    S1 = ["step1/m1_t1.jsonl", "step1/m1_t0.jsonl", "step1/m1_t0.5.jsonl"]
    t1, t0, t5 = (lambda f=f: games(f) for f in S1)
    v6(456, S1, "M1 temperature 1 wins", "78", lambda: wins(t1()))
    v6(456, S1, "M1 temperature 1 win %", "13.0", lambda: pct(wins(t1()), 600))
    v6(456, S1, "M1 temperature 0 wins", "182", lambda: wins(t0()))
    v6(456, S1, "M1 temperature 0 win %", "30.3", lambda: pct(wins(t0()), 600))
    v6(456, S1, "M1 temperature 0 Wilson low", "26.8", lambda: wilson(wins(t0()), 600)[0])
    v6(456, S1, "M1 temperature 0 Wilson high", "34.1", lambda: wilson(wins(t0()), 600)[1])
    v6(456, S1, "M1 temperature 0.5 wins", "163", lambda: wins(t5()))
    v6(456, S1, "M1 temperature 0.5 win %", "27.2", lambda: pct(wins(t5()), 600))
    for f, rec in ((t1, "101"), (t0, "39"), (t5, "54")):
        v6(457, S1, f"M1 ante-1 losses ({rec})", rec, lambda f=f: losses(f(), 1))
    v6(457, S1, "M1 seeds won at both temperatures 1 and 0", "51", lambda: both(t1(), t0()))
    v6(458, S1, "M1 seeds won only at temperature 1", "27", lambda: only(t1(), t0())[0])
    v6(458, S1, "M1 seeds won only at temperature 0", "131", lambda: only(t1(), t0())[1])

    # ---- step 2 (L533-539)
    S2 = ["step2/v6e_t0.jsonl", "step2/v6eb_t0.jsonl"]
    e, eb = (lambda f=f: games(f) for f in S2)
    v6(533, S2, "v6e temperature 0 wins", "254", lambda: wins(e()))
    v6(533, S2, "v6e temperature 0 win %", "42.3", lambda: pct(wins(e()), 600))
    v6(533, S2, "v6e Wilson low", "38.4", lambda: wilson(wins(e()), 600)[0])
    v6(533, S2, "v6e Wilson high", "46.3", lambda: wilson(wins(e()), 600)[1])
    for a, rec in zip(range(1, 9), "29 27 25 25 42 52 69 77".split()):
        v6(533, S2, f"v6e losses at ante {a}", rec, lambda a=a: losses(e(), a))
    v6(536, S2, "v6eb temperature 0 wins", "245", lambda: wins(eb()))
    v6(536, S2, "v6eb temperature 0 win %", "40.8", lambda: pct(wins(eb()), 600))
    v6(536, S2, "v6eb ante-1 losses", "29", lambda: losses(eb(), 1))
    v6(538, S2, "seeds won only by v6e at temperature 0", "99", lambda: only(e(), eb())[0])
    v6(538, S2, "seeds won only by v6eb at temperature 0", "90", lambda: only(e(), eb())[1])
    v6(539, S2, "McNemar z v6e vs v6eb", "0.65", lambda: mcnemar(e(), eb()))

    # ---- DAgger round 1 vs twin (L676-686)
    D = ["dagger/r1_t0.jsonl", "dagger/twin_t0.jsonl"]
    r1, tw = (lambda f=f: games(f) for f in D)
    for g, name, w_, p_, lo, hi, ls in ((r1, "round 1", "244", "40.7", "36.8", "44.6", "23 32 18 24 43 66 70 80"),
                                        (tw, "twin", "273", "45.5", "41.6", "49.5", "15 14 9 32 56 48 72 81")):
        ln = 676 if name == "round 1" else 677
        v6(ln, D, f"{name} t0 wins", w_, lambda g=g: wins(g()))
        v6(ln, D, f"{name} t0 win %", p_, lambda g=g: pct(wins(g()), 600))
        v6(ln, D, f"{name} Wilson low", lo, lambda g=g: wilson(wins(g()), 600)[0])
        v6(ln, D, f"{name} Wilson high", hi, lambda g=g: wilson(wins(g()), 600)[1])
        for a, rec in zip(range(1, 9), ls.split()):
            v6(ln, D, f"{name} losses at ante {a}", rec, lambda g=g, a=a: losses(g(), a))
    v6(680, D, "seeds won only by round 1 vs twin", "70", lambda: only(r1(), tw())[0])
    v6(680, D, "seeds won only by twin vs round 1", "99", lambda: only(r1(), tw())[1])
    v6(680, D, "McNemar z round 1 vs twin", "-2.23", lambda: mcnemar(r1(), tw()))

    # ---- test S (L727-729)
    S = ["gold/v6dt_t0_s8.jsonl"]
    s8 = lambda: games(S[0])
    v6(727, S, "Gold wins", "0", lambda: wins(s8()))
    v6(727, S, "95% upper bound on the win rate (rule of three, 3/n) %", "0.5", lambda: 300 / len(s8()))
    v6(727, S, "blinds per game", "6.98", lambda: mean(s8(), "blinds"))
    v6(727, S, "near wins", "0", lambda: sum(x["near_win"] for x in s8()))
    for a, rec in zip(range(1, 9), "46 155 233 128 32 6 0 0".split()):
        v6(728, S, f"losses at ante {a}", rec, lambda a=a: losses(s8(), a))
    v6(728, S, "games ended by ante 4", "562", lambda: sum(1 for x in s8() if not x["won"] and x["ante"] <= 4))

    # ---- test X (L799-807)
    X = ["gold/x_s7.jsonl", "gold/x_s8.jsonl", "gold/v6dt_t0_s7.jsonl", "gold/v6dt_t0_s8.jsonl"]
    x7, x8, b7, b8 = (lambda f=f: games(f) for f in X)
    for g, lab, bl, over, ln in ((b7, "Orange, without", "8.39", "293", 801), (x7, "Orange, test X", "7.80", "345", 802),
                                 (b8, "Gold, without", "6.98", "434", 803), (x8, "Gold, test X", "6.12", "455", 804)):
        v6(ln, X, f"{lab}: blinds per game", bl, lambda g=g: mean(g(), "blinds"))
        v6(ln, X, f"{lab}: over by ante 3", over, lambda g=g: sum(1 for x in g() if not x["won"] and x["ante"] <= 3))
        v6(ln, X, f"{lab}: wins", "0", lambda g=g: wins(g()))
    for g, b, lab, ch, z, bws, ln in ((x7, b7, "Orange", "-0.59", "-5.24", "129 206 265", 802),
                                      (x8, b8, "Gold", "-0.86", "-6.62", "159 298 143", 804)):
        v6(ln, X, f"{lab}: paired change in blinds", ch, lambda g=g, b=b: paired_diff(g(), b(), "blinds")[0])
        v6(ln, X, f"{lab}: paired z", z, lambda g=g, b=b: paired_diff(g(), b(), "blinds")[1])
        for i, (nm, rec) in enumerate(zip(("better", "worse", "same"), bws.split())):
            v6(ln, X, f"{lab}: seeds {nm}", rec, lambda g=g, b=b, i=i: paired_diff(g(), b(), "blinds")[2 + i])
    for g, lab, times, gms, ln in ((x7, "Orange", "1,162", "435", 802), (x8, "Gold", "3,152", "572", 804)):
        v6(ln, X, f"{lab}: model's move removed (times)", times, lambda g=g: sum(x["stickers"]["changed"] for x in g()))
        v6(ln, X, f"{lab}: model's move removed (games)", gms, lambda g=g: sum(1 for x in g() if x["stickers"]["changed"]))

    # ---- v6g at temperature 0 (L910-916)
    G = ["gold/v6g_t0_s1.jsonl", "gold/v6g_t0_s8.jsonl", "dagger/twin_t0.jsonl"]
    w1, w8, dt = (lambda f=f: games(f) for f in G)
    for g, lab, wn, bl, an in ((dt, "v6dt White", "273", "17.23", "7.29"), (w1, "v6g White", "174", "17.89", "6.56"),
                               (w8, "v6g Gold", "0", "9.92", "3.91")):
        v6(910, G, f"{lab}: wins", wn, lambda g=g: wins(g()))
        v6(911, G, f"{lab}: blinds per game", bl, lambda g=g: mean(g(), "blinds"))
        v6(912, G, f"{lab}: mean ante reached", an, lambda g=g: mean(g(), "ante"))
    v6(914, G, "v6dt White: wins with all 24 blinds", "16", lambda: sum(1 for x in dt() if x["won"] and x["blinds"] >= 24))
    v6(914, G, "v6g White: wins with all 24 blinds", "173", lambda: sum(1 for x in w1() if x["won"] and x["blinds"] >= 24))
    v6(916, G, "White discordant: won only by v6g", "51", lambda: only(w1(), dt())[0])
    v6(916, G, "White discordant: won only by v6dt", "150", lambda: only(w1(), dt())[1])
    v6(916, G, "White McNemar z", "-6.98", lambda: mcnemar(w1(), dt()))

    # ---- the skip test (L956-959)
    N = ["gold/v6dt_t0_s1_noskip.jsonl"]
    ns = lambda: games(N[0])
    v6(956, N, "decisions with a skip removed", "8,143", lambda: sum(x["no_skip"]["filtered"] for x in ns()))
    v6(956, N, "of them changed v6dt's move", "1,441", lambda: sum(x["no_skip"]["changed"] for x in ns()))
    v6(956, N, "changed a game", "2.40", lambda: sum(x["no_skip"]["changed"] for x in ns()) / len(ns()))
    v6(958, N, "wins without skips", "259", lambda: wins(ns()))
    v6(958, N, "mean ante reached", "7.24", lambda: mean(ns(), "ante"))
    for a, rec in zip(range(1, 9), "16 15 11 22 53 66 78 80".split()):
        v6(959, N, f"losses at ante {a}", rec, lambda a=a: losses(ns(), a))

    # ---- Blue at Gold (L985-989): the 600 eval seeds of a file later extended to 9,000 seeds
    B = ["gold/v6g_t0_s8_blue.jsonl", "gold/v6g_t1_s8_blue.jsonl"]
    bl = lambda: games(B[0], 600)
    rd = lambda: games("gold/v6g_t0_s8.jsonl")
    bt1 = lambda: games(B[1])
    v6(985, B, "Blue mean ante reached (the 600 eval seeds)", "4.38", lambda: mean(bl(), "ante"))
    v6(985, B, "paired mean ante, Blue - Red Gold", "+0.47", lambda: paired_diff(bl(), rd(), "ante")[0])
    v6(986, B, "paired z", "9.77", lambda: paired_diff(bl(), rd(), "ante")[1])
    v6(986, B, "Blue wins", "1", lambda: wins(bl()))
    v6(986, B, "Blue near wins", "4", lambda: sum(x["near_win"] for x in bl()))
    for a, rec in zip(range(1, 9), "16 33 86 163 204 76 16 5".split()):
        v6(987, B, f"Blue losses at ante {a}", rec, lambda a=a: losses(bl(), a))
    v6(988, B, "B2 temperature 1 wins of 3,000", "5", lambda: wins(bt1()))
    v6(989, B, "B2 near wins", "11", lambda: sum(x["near_win"] for x in bt1()))
    v6(989, B, "B2 blinds per game", "10.95", lambda: mean(bt1(), "blinds"))

    # ---- v6gd vs v6g (L1138): v6g's Red numbers, the 600 eval seeds of a 9,000-seed file
    R = ["gold/v6g_t0_s8_red.jsonl"]
    v6(1138, R, "v6g Red Gold blinds per game (the 600 eval seeds)", "9.923", lambda: mean(games(R[0], 600), "blinds"))
    v6(1138, R, "v6g Red Gold wins (the 600 eval seeds)", "0", lambda: wins(games(R[0], 600)))

    # ---- v7 decks (docs/hypotheses-v7.md L98-116), analysis/v7_decks_report.py's statistics
    TEACH = {"blue": 24, "yellow": 21, "zodiac": 17, "green": 13, "magic": 15, "abandoned": 11, "red": 12, "erratic": 10,
             "ghost": 12, "checkered": 12, "anaglyph": 8, "nebula": 10, "painted": 5, "plasma": 6, "black": 3}
    rows = {"blue": (102, "109", "1000", "10.90", "9.12", "12.98", "0.454"), "yellow": (103, "100", "999", "10.01", "8.30", "12.03", "0.477"),
            "zodiac": (104, "67", "1000", "6.70", "5.31", "8.42", "0.394"), "green": (105, "62", "1000", "6.20", "4.87", "7.87", "0.477"),
            "magic": (106, "48", "1000", "4.80", "3.64", "6.31", "0.320"), "abandoned": (107, "40", "1000", "4.00", "2.95", "5.40", "0.364"),
            "red": (108, "38", "1000", "3.80", "2.78", "5.17", "0.317"), "erratic": (109, "37", "1000", "3.70", "2.70", "5.06", "0.370"),
            "ghost": (110, "36", "998", "3.61", "2.62", "4.95", "0.301"), "checkered": (111, "32", "1000", "3.20", "2.28", "4.48", "0.267"),
            "anaglyph": (112, "28", "1000", "2.80", "1.94", "4.02", "0.350"), "nebula": (113, "27", "999", "2.70", "1.86", "3.90", "0.270"),
            "painted": (114, "20", "1000", "2.00", "1.30", "3.07", "0.400"), "plasma": (115, "9", "1000", "0.90", "0.47", "1.70", "0.150"),
            "black": (116, "6", "1000", "0.60", "0.28", "1.30", "0.200")}
    V7 = "docs/hypotheses-v7.md"
    vd = lambda d: games(f"v7_decks/v7xs_b_{d}.jsonl")
    vf = [f"v7_decks/v7xs_b_{d}.jsonl" for d in TEACH]
    for d, (ln, w_, n_, r_, lo, hi, rr) in rows.items():
        claim(V7, ln, vf, f"{d}: wins", w_, lambda d=d: wins(vd(d)))
        claim(V7, ln, vf, f"{d}: games", n_, lambda d=d: len(vd(d)))
        claim(V7, ln, vf, f"{d}: rate %", r_, lambda d=d: pct(wins(vd(d)), len(vd(d))))
        claim(V7, ln, vf, f"{d}: Wilson low %", lo, lambda d=d: wilson(wins(vd(d)), len(vd(d)))[0])
        claim(V7, ln, vf, f"{d}: Wilson high %", hi, lambda d=d: wilson(wins(vd(d)), len(vd(d)))[1])
        claim(V7, ln, vf, f"{d}: r = rate / teacher", rr, lambda d=d: pct(wins(vd(d)), len(vd(d))) / TEACH[d])
    ref = lambda: sum(wins(vd(d)) for d in ("blue", "green", "yellow"))
    claim(V7, 98, vf, "r_ref wins (Blue + Green + Yellow)", "271", ref)
    claim(V7, 98, vf, "r_ref games", "2,999", lambda: sum(len(vd(d)) for d in ("blue", "green", "yellow")))
    claim(V7, 98, vf, "r_ref", "0.467", lambda: pct(ref(), sum(len(vd(d)) for d in ("blue", "green", "yellow"))) / ((24 + 21 + 13) / 3))
    rate = lambda d: wins(vd(d)) / len(vd(d))
    claim(V7, 120, vf, "C1: lowest deck (1 = Black)", "1", lambda: int(min(TEACH, key=rate) == "black"))
    claim(V7, 120, vf, "C2: highest deck (1 = Blue)", "1", lambda: int(max(TEACH, key=rate) == "blue"))

    # ---- add7 (docs/hypotheses-v7.md L245-255), analysis/v7_add7_report.py's statistics
    DECKS = ["magic", "red", "ghost", "checkered", "nebula", "plasma", "black", "blue", "green", "yellow", "zodiac",
             "abandoned", "erratic", "anaglyph", "painted"]
    af = [f"v7_add7/{p}_b_{d}.jsonl" for p in ("add7", "base", "ctl") for d in DECKS]
    ag = lambda p, d: games(f"v7_add7/{p}_b_{d}.jsonl")
    for p, w_, n_, r_ in (("base", "918", "15,000", "6.12"), ("ctl", "938", "14,999", "6.25"), ("add7", "1,016", "15,000", "6.77")):
        claim(V7, 245, af, f"{p}: wins over 15 decks", w_, lambda p=p: sum(wins(ag(p, d)) for d in DECKS))
        claim(V7, 245, af, f"{p}: games", n_, lambda p=p: sum(len(ag(p, d)) for d in DECKS))
        claim(V7, 245, af, f"{p}: rate %", r_, lambda p=p: pct(sum(wins(ag(p, d)) for d in DECKS), sum(len(ag(p, d)) for d in DECKS)))
    per = ("5.5 6.4 8.4; 5.6 6.4 5.5; 5.7 4.5 6.3; 4.9 5.2 6.3; 6.9 6.0 5.8; 2.1 1.6 4.5; 1.2 1.6 2.4; 13.4 12.5 14.2; "
           "8.9 9.1 8.2; 12.9 13.4 13.8; 9.4 9.6 8.9; 4.1 5.3 5.3; 4.8 4.7 5.5; 4.5 4.9 4.3; 1.9 2.6 2.2").split("; ")
    for d, trio in zip(DECKS, per):
        for p, rec in zip(("base", "ctl", "add7"), trio.split()):
            claim(V7, 247, af, f"{d} {p} rate %", rec, lambda p=p, d=d: pct(wins(ag(p, d)), len(ag(p, d))))
    GRP = {"F": DECKS[:7], "T": ["blue", "green", "yellow"], "U": ["zodiac", "abandoned", "erratic", "anaglyph", "painted"],
           "all": DECKS}

    def pdiff(a, b, grp):
        d = []
        for deck in GRP[grp]:
            A = {x["seed"]: x for x in ag(a, deck)}
            B = {x["seed"]: x for x in ag(b, deck)}
            d += [int(A[s]["won"]) - int(B[s]["won"]) for s in A if s in B]
        m = sum(d) / len(d)
        se = math.sqrt(sum((v - m) ** 2 for v in d) / (len(d) - 1) / len(d))
        return 100 * m, 100 * (m - 1.96 * se), 100 * (m + 1.96 * se)
    diffs = {("add7", "ctl"): "F +1.07 +0.52 +1.62; T +0.40 -0.74 +1.54; U -0.18 -0.82 +0.46; all +0.52 +0.11 +0.93",
             ("ctl", "base"): "F -0.03 -0.53 +0.47; T -0.07 -1.22 +1.09; U +0.48 -0.13 +1.09; all +0.13 -0.25 +0.52",
             ("add7", "base"): "F +1.04 +0.51 +1.58; T +0.33 -0.81 +1.48; U +0.30 -0.32 +0.92; all +0.65 +0.26 +1.05"}
    for (a, b), txt in diffs.items():
        ln = {("add7", "ctl"): 253, ("ctl", "base"): 254, ("add7", "base"): 255}[(a, b)]
        for part in txt.split("; "):
            grp, m, lo, hi = part.split()
            for i, (nm, rec) in enumerate((("difference", m), ("95% low", lo), ("95% high", hi))):
                claim(V7, ln, af, f"{a} - {b}, {grp}: {nm} (points)", rec, lambda a=a, b=b, grp=grp, i=i: pdiff(a, b, grp)[i])

    # ---- rehearsal-test (docs/hypotheses-cplusplus.md L79-83), tools/rehearsal_test.py totals()
    C = "docs/hypotheses-cplusplus.md"
    RF = ["experiments/rehearsal-test/games.jsonl"]
    tot = {}

    def totals():
        if not tot:
            sys.path.insert(0, os.path.join(ROOT, "tools"))
            import rehearsal_test
            recs = [r for r in lines(RF[0]) if "plain" in r and "rehearsed" in r]
            tot.update(rehearsal_test.totals(recs))
        return tot
    claim(C, 79, RF, "games scored", "596", lambda: totals()["games"])
    claim(C, 79, RF, "new stickers without rehearsal", "93", lambda: totals()["plain"]["new_stickers"])
    claim(C, 79, RF, "new stickers with rehearsal", "138", lambda: totals()["rehearsed"]["new_stickers"])
    claim(C, 79, RF, "times as many", "1.48", lambda: totals()["times_as_many"])
    claim(C, 79, RF, "extra per 100 games", "+7.55", lambda: totals()["extra_stickers_per_100_games"]["mean"])
    claim(C, 80, RF, "extra per 100 games, 95% low", "4.69", lambda: totals()["extra_stickers_per_100_games"]["low95"])
    claim(C, 80, RF, "extra per 100 games, 95% high", "10.41", lambda: totals()["extra_stickers_per_100_games"]["high95"])
    claim(C, 80, RF, "different jokers stickered without", "30", lambda: totals()["plain"]["different_jokers"])
    claim(C, 80, RF, "different jokers stickered with", "57", lambda: totals()["rehearsed"]["different_jokers"])
    claim(C, 81, RF, "Gold wins without", "68", lambda: totals()["plain"]["won"])
    claim(C, 81, RF, "Gold wins with", "64", lambda: totals()["rehearsed"]["won"])
    claim(C, 81, RF, "win rate change, points", "-0.67", lambda: totals()["win_rate_change_points"]["mean"])
    claim(C, 81, RF, "win rate change, 95% low", "-1.6", lambda: totals()["win_rate_change_points"]["low95"])
    claim(C, 81, RF, "win rate change, 95% high", "+0.26", lambda: totals()["win_rate_change_points"]["high95"])
    claim(C, 83, RF, "seconds a game with rehearsal", "37.2", lambda: totals()["rehearsed"]["seconds_a_game"])
    claim(C, 83, RF, "seconds a game without", "4.1", lambda: totals()["plain"]["seconds_a_game"])

    # ---- win-counts (docs/hypotheses-cplusplus.md L687-695), tools/counts_test.py results()
    WF = ["experiments/win-counts/games.jsonl"]
    res = {}

    def results():
        if not res:
            sys.path.insert(0, os.path.join(ROOT, "tools"))
            import counts_test
            res.update(counts_test.results(games(WF[0])))
        return res
    claim(C, 687, WF, "pairs", "2,284", lambda: len(games(WF[0])))
    claim(C, 687, WF, "games", "4,568", lambda: results()["runs"])
    claim(C, 687, WF, "hours of play", "9.05", lambda: results()["hours"])
    claim(C, 692, WF, "W1 paired score, h a game", "+0.0202", lambda: results()["all"]["score_diff"])
    claim(C, 692, WF, "W1 95% low", "0.0119", lambda: results()["all"]["score_low95"])
    claim(C, 692, WF, "W1 95% high", "0.0286", lambda: results()["all"]["score_high95"])
    claim(C, 693, WF, "W2 open 1-10 per-hour ratio", "18.3", lambda: results()["open_1_10"]["per_hour_ratio"])
    claim(C, 693, WF, "W2 rule's boxes at open 1-10", "36", lambda: results()["open_1_10"]["rule"]["boxes"])
    claim(C, 693, WF, "W2 Stake's boxes at open 1-10", "2", lambda: results()["open_1_10"]["stake"]["boxes"])
    claim(C, 694, WF, "W3 sticker-hours ratio", "0.33", lambda: results()["sticker_hours"]["ratio"])
    claim(C, 695, WF, "W4 31+ open, 95% low", "-0.0012", lambda: results()["open_31_up"]["score_low95"])
    claim(C, 695, WF, "W4 31+ open, 95% high", "0.0004", lambda: results()["open_31_up"]["score_high95"])


# ---------------------------------------------------------------- comparing
def num(s):
    return float(s.replace(",", "").replace("−", "-").replace("+", "").replace("%", ""))


def at_precision(value, recorded):
    """value rounded to the record's decimals, in the record's style; match if equal as numbers."""
    r = recorded.replace(",", "").replace("−", "-").replace("%", "")
    dec = len(r.split(".")[1]) if "." in r else 0
    if isinstance(value, str):
        value = float(value)
    shown = f"{value:+.{dec}f}" if r.startswith("+") else f"{value:.{dec}f}"
    if shown in ("-0", "-0.0", "-0.00"):
        shown = shown[1:]
    return shown, abs(round(float(value), dec) - num(recorded)) < 10 ** -(dec + 3) or shown.lstrip("+") == r.lstrip("+")


def run(work, out_csv=OUT):
    global WORK
    WORK = work
    build_claims()
    out = []
    for c in CLAIMS:
        try:
            v = c["fn"]()
            shown, ok = at_precision(v, c["recorded"])
            err = ""
        except Exception as e:  # a claim that can't be computed is reported, not dropped
            shown, ok, err = "", False, f"{type(e).__name__}: {e}"
        out.append({"doc": c["doc"], "line": c["line"], "files": " ".join(c["files"]), "what": c["what"],
                    "recorded": c["recorded"], "recomputed": shown, "match": "yes" if ok else "NO", "error": err})
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    return out


def file_verdicts(out):
    """{file: (claims, mismatches)} for every file a claim names."""
    v = {}
    for r in out:
        for f in r["files"].split():
            n, bad = v.get(f, (0, []))
            v[f] = (n + 1, bad + ([r] if r["match"] != "yes" else []))
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="the work folder, or the archive's zips unzipped into one folder")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    out = run(os.path.expanduser(a.work), a.out)
    bad = [r for r in out if r["match"] != "yes"]
    print(f"{len(out)} numbers of the record recomputed; {len(out) - len(bad)} match at the record's precision, "
          f"{len(bad)} don't -> {a.out}")
    for r in bad:
        print(f"  {r['doc']} L{r['line']}: {r['what']}: record {r['recorded']}, recomputed {r['recomputed'] or '-'}"
              f"{'  ' + r['error'] if r['error'] else ''}")
    fv = file_verdicts(out)
    print(f"files: {sum(1 for n, b in fv.values() if not b)} of {len(fv)} recomputed in full")


if __name__ == "__main__":
    main()
