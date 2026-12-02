"""phi_build's predictive validity: the before step x GROWTH T / A / B (docs/hypotheses-v6.md, 2026-12-01 18:35).
Claude's, reviewed by chud.

    python3 analysis/phi_validity.py collect <game source> <teacher_games.jsonl> <growth teacher.jsonl> <out.jsonl> [max games]
    python3 analysis/phi_validity.py report <out.jsonl>

collect: the teacher games of the 16:49 sample's test half, replayed in our harness from their codes (the label
step's mapping, as analysis/growth_options.py). At every round's first move and every shop state with a valued
offer: phi_build and every offer's value under 6 variants (before step off/on x GROWTH T/A/B; A and B fit on the
sample's fit half), the teacher's move, the round. At the end: the final round.
"""
import hashlib, json, os, random, sys
from collections import defaultdict
from multiprocessing import Pool

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "train")); sys.path.insert(0, os.path.join(ROOT, "harness"))
sys.path.insert(0, os.path.join(ROOT, "reproduce", "antezero")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import growth_options as GO  # noqa: E402

VARIANTS = [(b, g) for b in (False, True) for g in ("T", "A", "B")]
CTX = {}


def setup(src, A, EV):
    CTX.update(src=src, A=A, EV=EV)


def rates(kind, c, rd, c0):
    if kind == "T":
        return None
    A, EV = CTX["A"], CTX["EV"]
    if kind == "A":
        return {n: A.get(n, GO.GROWTH[n][GO.FIELD[n]]) for n in GO.GROWTH}
    return {n: GO.b_rate(n, c, rd, c0, A, EV) for n in GO.GROWTH}


def measure(s, c, rd, c0):
    H, lua = s.H, s.env.lua
    out = {}
    for b, g in VARIANTS:
        H._phi_before = b
        r = rates(g, c, rd, c0)
        H._growth_override = lua.table_from(r) if r else None
        H._phi_cache = None
        phi = float(H.build_power_fresh()[0])
        ov = [int(x) for x in str(H.offer_values()).split()] if H._encoded_actions else []
        out[f"{'on' if b else 'off'}-{g}"] = (round(phi, 5), ov)
    H._phi_before, H._growth_override, H._phi_cache = False, None, None
    return out


_SIM = None


def one(rec):
    global _SIM
    import lockstep as L
    from teach_az import map_code, parse_desc
    if _SIM is None:
        from sim import Sim
        _SIM = Sim(CTX["src"], fast=True, mode="ordered-capped", enc=2, build_phi=True, offer_values=True)
    s = _SIM
    env, H = s.env, s.H
    s.reset(rec["seed"], rec["back"], int(rec["stake"]))
    rows, c0, last = [], None, None
    try:
        for code in rec["codes"]:
            if env.done:
                break
            op = code.split()[0]
            if op in ("sort", "move_hand"):
                kind, i, j, cards = L.translate(code)
                lt = env.lua.table_from({"type": kind})
                if i is not None: lt.i = i
                if j is not None: lt.j = j
                if H.step(lt) < 0:
                    raise RuntimeError(f"never settled after {code}")
                H._encoded_actions = None
                continue
            obs = s.observe()
            st = H.state_name()
            rd = int(env.lua.eval("G.GAME.round"))
            descs = [str(H.action_desc(n + 1)) for n in range(len(obs["act"]))]
            idx, _ = map_code(code, descs)
            first = st == "SELECTING_HAND" and rd != last
            if first:
                last = rd
            if first or st == "SHOP":
                c, _ = GO._parse(env.lua.execute(GO.READ, env.lua.table_from(GO.FIELD)))
                if c0 is None:
                    c0 = c
                m = measure(s, c, rd - 1, c0)
                valued = any(any(v) for _, v in m.values())
                if first or valued:
                    rows.append({"st": st, "round": rd, "ante": int(env.lua.eval("G.GAME.round_resets.ante")),
                                 "a": idx, "m": m})
            if idx is None:
                L.env_apply(env, L.translate(code)); H._encoded_actions = None
                continue
            _, _, _, cards, lead, srcp = parse_desc(descs[idx])
            if (lead is not None and lead != cards[0]) or (srcp is not None and srcp != cards[-1]):
                kind2, i2, j2, c2 = L.translate(code)
                exact = {"type": kind2, "cards": env.lua.table_from(list(c2))}
                if i2 is not None:
                    exact["i"] = i2
                H._encoded_actions[idx + 1] = env.lua.table_from(exact)
            s.step(idx)
        err = None
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {str(e)[:200]}"
    return {"seed": rec["seed"], "back": rec["back"], "final_round": int(env.lua.eval("G.GAME.round")),
            "won": bool(env.won), "rows": rows, "error": err}


def collect(argv):
    src, tg_path, gt_path, out = argv[:4]
    n = int(argv[4]) if len(argv) > 4 else 400
    games = [json.loads(l) for l in open(gt_path)]
    games = [g for g in games if not g.get("error")]
    fit = [g for g in games if not GO.is_test(g["seed"])]
    test_seeds = {g["seed"] for g in games if GO.is_test(g["seed"])}
    A, EV = GO.per_round_rates(fit)
    recs = [json.loads(l) for l in open(tg_path)]
    recs = sorted((r for r in recs if r["seed"] in test_seeds),
                  key=lambda r: hashlib.sha256(("validity:" + r["seed"]).encode()).hexdigest())[:n]
    done = {json.loads(l)["seed"] for l in open(out)} if os.path.exists(out) else set()
    jobs = [r for r in recs if r["seed"] not in done]
    print(f"{len(jobs)} games ({len(done)} done); A fit on {len(fit)} games", flush=True)
    with open(out, "a") as f, Pool(int(os.environ.get("W", "2")), initializer=setup, initargs=(src, A, EV)) as p:
        for k, res in enumerate(p.imap_unordered(one, jobs), 1):
            f.write(json.dumps(res) + "\n"); f.flush()
            if k % 20 == 0:
                print(k, flush=True)


# ---------------------------------------------------------------- report

def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    if len(x) < 3:
        return None
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5; sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return sxy / (sx * sy) if sx and sy else None


def m1(games, v):
    by = defaultdict(lambda: ([], []))
    for g in games:
        for r in g["rows"]:
            if r["st"] == "SELECTING_HAND":
                by[r["ante"]][0].append(r["m"][v][0]); by[r["ante"]][1].append(g["final_round"] - r["round"])
    tot = w = 0.0
    for a, (x, y) in by.items():
        rho = spearman(x, y)
        if rho is not None:
            tot += rho * len(x); w += len(x)
    return tot / w if w else float("nan")


def m2(games, v):
    hit = n = 0
    for g in games:
        for r in g["rows"]:
            if r["st"] != "SHOP" or r["a"] is None:
                continue
            vals = {k: x for k, x in enumerate(r["m"]["off-T"][1]) if any(r["m"][u][1][k] for u in r["m"])}
            if len(vals) < 2 or r["a"] not in vals:
                continue
            ov = r["m"][v][1]
            n += 1
            hit += int(max(vals, key=lambda k: ov[k]) == r["a"])
    return hit / n if n else float("nan"), n


def report(argv):
    games = [json.loads(l) for l in open(argv[0])]
    games = [g for g in games if not g.get("error")]
    names = [f"{'on' if b else 'off'}-{g}" for b, g in VARIANTS]
    print(f"{len(games)} games, {sum(len(g['rows']) for g in games)} states")
    base = {v: (m1(games, v), m2(games, v)) for v in names}
    for v in names:
        print(f"  {v:6s} M1 {base[v][0]:.4f}   M2 {base[v][1][0]:.4f} (n {base[v][1][1]})")
    rng = random.Random(1201)
    pairs = [("on-T", "off-T"), ("on-A", "off-A"), ("on-B", "off-B"), ("off-B", "off-T"), ("off-A", "off-T"),
             ("off-B", "off-A")]
    boots = {p: ([], []) for p in pairs}
    for _ in range(2000):
        smp = [games[rng.randrange(len(games))] for _ in games]
        cache = {v: (m1(smp, v), m2(smp, v)[0]) for v in names}
        for a, b in pairs:
            boots[(a, b)][0].append(cache[a][0] - cache[b][0]); boots[(a, b)][1].append(cache[a][1] - cache[b][1])
    out = {"base": base, "diff": {}}
    for (a, b), (d1, d2) in boots.items():
        d1 = sorted(x for x in d1 if x == x); d2 = sorted(x for x in d2 if x == x)
        ci = lambda d: (d[int(0.025 * len(d))], d[int(0.975 * len(d)) - 1])  # noqa: E731
        e1, e2 = base[a][0] - base[b][0], base[a][1][0] - base[b][1][0]
        print(f"  {a} - {b}: M1 {e1:+.4f} [{ci(d1)[0]:+.4f}, {ci(d1)[1]:+.4f}]   M2 {e2:+.4f} [{ci(d2)[0]:+.4f}, {ci(d2)[1]:+.4f}]")
        out["diff"][f"{a} - {b}"] = {"M1": [e1, *ci(d1)], "M2": [e2, *ci(d2)]}
    json.dump(out, open(os.path.splitext(argv[0])[0] + "_report.json", "w"), indent=1)


if __name__ == "__main__":
    {"collect": collect, "report": report}[sys.argv[1]](sys.argv[2:])
