"""phi_build's GROWTH options measured against each other (docs/hypotheses-v6.md, 2026-12-01 16:49 section).
Claude's, reviewed by chud.

    python3 analysis/growth_options.py collect <game source> <out.jsonl> teacher <teacher_games.jsonl> [N]
    python3 analysis/growth_options.py collect <game source> <out.jsonl> train <games.jsonl.gz>[,<more>]
    python3 analysis/growth_options.py report <teacher.jsonl> <train.jsonl>

collect replays games in our harness and writes, per game, one row per round (at the round's first move): the
round, every held joker in GROWTH (name, sort_id, field values) and the counters a player can see. Teacher games
(AnteZero's, recorded by reproduce/antezero/teach_az.py) are replayed from their codes by that script's own
mapping, without the lockstep compare (labeling already passed it); none of AnteZero's code is used here.
report fits and scores the estimators T, A-same, A-other, B, Z as registered.
"""
import gzip, hashlib, json, os, random, re, sys
from collections import defaultdict
from multiprocessing import Pool

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "train")); sys.path.insert(0, os.path.join(ROOT, "harness"))
sys.path.insert(0, os.path.join(ROOT, "reproduce", "antezero"))

lua_src = open(os.path.join(ROOT, "harness", "build_phi.lua")).read()
_blk = lua_src[lua_src.index("local GROWTH = {"):lua_src.index("}\n", lua_src.index("local GROWTH = {")) + 1]
GROWTH = {}
for _n, _body in re.findall(r'\["([^"]+)"\]\s*=\s*\{([^}]*)\}', _blk):
    GROWTH[_n] = {(a or b): float(c) for a, b, c in re.findall(r'(?:\["([^"]+)"\]|(\w+))\s*=\s*(-?[\d.]+)', _body)}
FIELD = {n: [k for k in d if k != "floor"][0] for n, d in GROWTH.items()}
HORIZON = 6
SHRINK = 2.0      # rounds of weight on the policy's event rate (B)

READ = r"""local fields = ...
local g = G.GAME
local out = {round = g.round, deck = #G.playing_cards, j = {}, h = {}}
for _, c in ipairs(G.jokers.cards) do
  local p = fields[c.ability.name]
  if p then
    local a, b = p:match('^([^.]+)%.(.+)$')
    local v
    if a then v = c.ability[a] and c.ability[a][b] else v = c.ability[p] end
    if type(v) == 'number' then out.j[#out.j + 1] = c.ability.name .. '|' .. c.sort_id .. '|' .. v end
  end
end
local tot = 0
for name, h in pairs(g.hands) do tot = tot + (h.played or 0); out.h[name] = h.played or 0 end
out.hands = tot
local rs = g.round_scores or {}
out.discarded = rs.cards_discarded and rs.cards_discarded.amt or 0
out.rerolls = rs.times_rerolled and rs.times_rerolled.amt or 0
local cu = g.consumeable_usage_total or {}
out.planets = cu.planet or 0
local t = {}
t[#t+1] = 'r=' .. out.round; t[#t+1] = 'deck=' .. out.deck; t[#t+1] = 'hands=' .. out.hands
t[#t+1] = 'disc=' .. out.discarded; t[#t+1] = 'rer=' .. out.rerolls; t[#t+1] = 'pl=' .. out.planets
for _, k in ipairs({'Two Pair', 'Full House', 'Flush House', 'Straight', 'Straight Flush'}) do
  t[#t+1] = k .. '=' .. (out.h[k] or 0)
end
return table.concat(t, ';') .. '#' .. table.concat(out.j, ';')"""


def _parse(s):
    a, b = s.split("#")
    c = {}
    for kv in a.split(";"):
        k, v = kv.split("="); c[k] = float(v)
    js = []
    for x in (b.split(";") if b else []):
        n, sid, v = x.split("|"); js.append((n, int(sid), float(v)))
    return c, js


_SIM = None


def _sim(src):
    global _SIM
    if _SIM is None:
        from sim import Sim
        _SIM = Sim(src, fast=True, mode="ordered-capped", enc=2)
    return _SIM


def _reader(s, rows, last):
    if s.H.state_name() == "SELECTING_HAND":
        rd = int(s.env.lua.eval("G.GAME.round"))
        if rd != last[0]:
            last[0] = rd
            c, js = _parse(s.env.lua.execute(READ, s.env.lua.table_from(FIELD)))
            rows.append({"c": c, "j": js})


def collect_train(job):
    src, r = job
    s = _sim(src)
    s.reset(r["seed"], r["back"], int(r["stake"]))
    rows, last = [], [None]
    acts = r["acts"] if isinstance(r["acts"], list) else json.loads(r["acts"])
    for a in acts:
        _reader(s, rows, last)
        s.observe()
        _, _, done = s.step(int(a))
        if done:
            break
    return {"seed": r["seed"], "back": r["back"], "rows": rows}


def collect_teacher(job):
    src, rec = job
    import lockstep as L
    from teach_az import map_code, parse_desc
    s = _sim(src)
    env, H = s.env, s.H
    s.reset(rec["seed"], rec["back"], rec["stake"])
    rows, last = [], [None]
    try:
        for code in rec["codes"]:
            if env.done:
                break
            _reader(s, rows, last)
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
            descs = [H.action_desc(n + 1) for n in range(len(obs["act"]))]
            idx, _ = map_code(code, descs)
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
    return {"seed": rec["seed"], "back": rec["back"], "rows": rows, "error": err}


def collect(argv):
    src, out, kind, path = argv[:4]
    if kind == "teacher":
        n = int(argv[4]) if len(argv) > 4 else 1000
        ok = {json.loads(l)["seed"] for l in open(os.path.join(os.path.dirname(path), "games_w0.jsonl"))
              if "error" not in json.loads(l)}
        recs = [json.loads(l) for l in open(path)]
        recs = sorted((r for r in recs if r["seed"] in ok),
                      key=lambda r: hashlib.sha256(("growth-sample:" + r["seed"]).encode()).hexdigest())[:n]
        fn = collect_teacher
    else:
        recs = [json.loads(l) for f in path.split(",") for l in gzip.open(f, "rt")]
        fn = collect_train
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["seed"] for l in open(out)}
    jobs = [(src, r) for r in recs if r["seed"] not in done]
    print(f"{len(jobs)} games ({len(done)} done)", flush=True)
    with open(out, "a") as f, Pool(int(os.environ.get("W", "2"))) as p:
        for k, res in enumerate(p.imap_unordered(fn, jobs, chunksize=2), 1):
            f.write(json.dumps(res) + "\n"); f.flush()
            if k % 50 == 0:
                print(k, flush=True)


# ---------------------------------------------------------------- report

def is_test(seed):
    return int(hashlib.sha256(f"growth-split:{seed}".encode()).hexdigest(), 16) % 2 == 0


EVENTS = {  # joker -> (per-event change, counter expression over c (counters), or None)
    "Spare Trousers": (2.0, lambda c: c["Two Pair"] + c["Full House"] + c["Flush House"]),
    "Runner": (15.0, lambda c: c["Straight"] + c["Straight Flush"]),
    "Ice Cream": (-5.0, lambda c: c["hands"]),
    "Ramen": (-0.01, lambda c: c["disc"]),
    "Constellation": (0.1, lambda c: c["pl"]),
    "Flash Card": (2.0, lambda c: c["rer"]),
    "Castle": (3.0, lambda c: c["disc"] / 4.0),
    "Hologram": (0.25, lambda c: c["deck"]),        # net deck growth: rate from the change, not the level
    "Green Joker": (1.0, lambda c: c["hands"]),     # + its discards at the policy's rate (see b_rate)
}


def instances(games):
    """(seed, name, value_now, value_in_6, counters_now, rounds_done, first_counters) per instance-round."""
    out = []
    for g in games:
        rows = g["rows"]
        if not rows:
            continue
        c0 = rows[0]["c"]
        byr = {int(r["c"]["r"]): r for r in rows}
        for r in rows:
            rd = int(r["c"]["r"])
            later = byr.get(rd + HORIZON)
            if not later:
                continue
            fut = {(n, sid): v for n, sid, v in later["j"]}
            for n, sid, v in r["j"]:
                if (n, sid) in fut:
                    out.append((g["seed"], n, v, fut[(n, sid)], r["c"], rd - 1, c0))
    return out


def per_round_rates(games):
    """A: per joker type, mean per-round growth over consecutive held rounds; and each counter's mean per round."""
    acc, cnt = defaultdict(float), defaultdict(int)
    ev_acc, ev_n = defaultdict(float), 0
    for g in games:
        rows = g["rows"]
        for r0, r1 in zip(rows, rows[1:]):
            if int(r1["c"]["r"]) != int(r0["c"]["r"]) + 1:
                continue
            f = {(n, sid): v for n, sid, v in r1["j"]}
            for n, sid, v in r0["j"]:
                if (n, sid) in f:
                    acc[n] += f[(n, sid)] - v; cnt[n] += 1
            for k in r0["c"]:
                ev_acc[k] += r1["c"][k] - r0["c"][k]
            ev_n += 1
    A = {n: acc[n] / cnt[n] for n in acc}
    EV = {k: v / max(ev_n, 1) for k, v in ev_acc.items()}
    return A, EV


def b_rate(n, c, rounds_done, c0, A, EV):
    if n == "Popcorn":
        return -4.0
    if n not in EVENTS:
        return A.get(n, GROWTH[n][FIELD[n]])
    d, f = EVENTS[n]
    run = f(c) - (f(c0) if n == "Hologram" else 0.0)
    pol = f(EV)
    ev = (run + SHRINK * pol) / (rounds_done + SHRINK)
    rate = d * ev
    if n == "Green Joker":         # minus discards: the policy's (A's) discard rate = hands rate - A's growth
        rate -= (pol - A.get(n, 2.0))
    return rate


def project(n, v, rate):
    p = v + HORIZON * rate
    fl = GROWTH[n].get("floor")
    return max(p, fl) if fl is not None else p


def score(test_inst, est):
    err = defaultdict(list)
    for seed, n, v, v6, c, rd, c0 in test_inst:
        rate = est(n, c, rd, c0)
        err[n].append(abs((project(n, v, rate) - v) - (v6 - v)))
    return {n: (sum(e) / len(e), len(e)) for n, e in err.items()}


def report(argv):
    samples = {}
    for name, path in (("teacher", argv[0]), ("train", argv[1])):
        games = [json.loads(l) for l in open(path)]
        games = [g for g in games if not g.get("error")]
        fit = [g for g in games if not is_test(g["seed"])]
        test = [g for g in games if is_test(g["seed"])]
        samples[name] = (fit, test)
    fits = {k: per_round_rates(v[0]) for k, v in samples.items()}
    res = {}
    for name, (fit, test) in samples.items():
        other = "train" if name == "teacher" else "teacher"
        A, EV = fits[name]
        Ao, EVo = fits[other]
        ti = instances(test)
        ests = {
            "T": lambda n, c, rd, c0: GROWTH[n][FIELD[n]],
            "A-same": lambda n, c, rd, c0, A=A: A.get(n, GROWTH[n][FIELD[n]]),
            "A-other": lambda n, c, rd, c0, Ao=Ao: Ao.get(n, GROWTH[n][FIELD[n]]),
            "B": lambda n, c, rd, c0, A=A, EV=EV: b_rate(n, c, rd, c0, A, EV),
            "B-otherprior": lambda n, c, rd, c0, Ao=Ao, EVo=EVo: b_rate(n, c, rd, c0, Ao, EVo),
            "Z": lambda n, c, rd, c0: 0.0,
        }
        sc = {k: score(ti, f) for k, f in ests.items()}
        types = sorted(n for n, (m, k) in sc["T"].items() if k >= 30)
        print(f"\n== {name} test half: {len(test)} games, {len(ti)} instance-rounds; types with >=30: {len(types)}")
        hdr = "| Joker | n | " + " | ".join(ests) + " | B uses |"
        print(hdr); print("|" + "---|" * (len(ests) + 3))
        for n in types:
            row = [n, str(sc["T"][n][1])] + [f"{sc[k][n][0]:.3g}" for k in ests]
            row.append("counter" if n in EVENTS or n == "Popcorn" else "A-same")
            print("| " + " | ".join(row) + " |")
        pooled = {k: sum(sc[k][n][0] / sc["T"][n][0] for n in types if sc["T"][n][0] > 0) /
                  max(1, sum(1 for n in types if sc["T"][n][0] > 0)) for k in ests}
        print("pooled (mean MAE / T's MAE): " + ", ".join(f"{k} {v:.3f}" for k, v in pooled.items()))
        res[name] = {"types": types, "pooled": pooled, "mae": {k: {n: sc[k][n] for n in types} for k in ests},
                     "A": A, "A_other": Ao}
    json.dump(res, open(os.path.join(os.path.dirname(argv[0]), "growth_options_report.json"), "w"), indent=1)


if __name__ == "__main__":
    {"collect": collect, "report": report}[sys.argv[1]](sys.argv[2:])
