"""What a student's size costs on this machine, before the size pilot is registered (descriptive).
Claude's, reviewed by chud.

    python3 tools/size_probe.py --src ~/balatro/local/source --data <labeled teacher folder> [--decisions 512]

For each candidate size of the v6 student (model.PhaseNet: two whole networks, encoding 4, offer and play values):
its parameter count; ms per decision acting (batch 1, one CPU thread, as a rollout or eval worker plays); and
decisions per second training (batch 256, forward + backward, on the GPU if there is one, else CPU). For scale,
the game's own ms per move (Sim step + observe with phi_build, offer and play values, as rollouts run it) on
three Gold routes.
"""
import argparse, glob, gzip, json, os, pickle, random, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "train")); sys.path.insert(0, os.path.join(ROOT, "harness"))

SIZES = [  # name, d, layers, heads
    ("xs", 96, 2, 4),
    ("s", 128, 3, 4),
    ("v6", 192, 4, 6),
    ("l", 256, 6, 8),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--decisions", type=int, default=512)
    ap.add_argument("--growth", default="az-gold-a")
    a = ap.parse_args()
    import torch
    from sim import Sim
    from model import PhaseNet, param_count
    from common import collate

    sim = Sim(a.src, fast=True, mode="ordered-capped", enc=4, build_phi=True, offer_values=True, play_values=True,
              growth=a.growth)
    n_vocab = len(sim.vocab)

    # real decisions from the labeled teacher data
    files = sorted(glob.glob(os.path.join(a.data, "games", "*.pkl.gz")))
    random.Random(1202).shuffle(files)
    decs = []
    for f in files:
        for x in pickle.load(gzip.open(f, "rb")):
            o = dict(x["obs"]); o["member"] = x["member"]; decs.append(o)
        if len(decs) >= a.decisions:
            break
    decs = decs[:a.decisions]
    print(f"{len(decs)} decisions from {a.data}; vocab {n_vocab}; torch {torch.__version__}; "
          f"cuda {torch.cuda.is_available()}", flush=True)

    # the game's own cost per move, as rollouts run it
    routes = [json.loads(l) for l in open(os.path.join(ROOT, "wins", "routes.jsonl"))]
    routes = [r for r in routes if int(r["stake"]) == 8 and r.get("actions") == "ordered-capped"][:3]
    n = 0; t0 = time.time()
    for r in routes:
        sim.reset(r["seed"], r["back"], 8)
        for act in r["acts"]:
            sim.observe(); _, _, done = sim.step(act); n += 1
            if done:
                break
    game_ms = 1000 * (time.time() - t0) / n
    print(f"game: {game_ms:.1f} ms per move ({n} moves, 3 Gold routes, phi/offer/play values on)", flush=True)

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    rows = []
    for name, d, L, h in SIZES:
        torch.set_num_threads(1)
        m = PhaseNet(n_vocab, d=d, layers=L, heads=h, enc=4, offer=True, play=True).eval()
        params = param_count(m)
        with torch.no_grad():
            for o in decs[:20]:
                m(*collate([o]))
            t0 = time.time()
            for o in decs[:200]:
                m(*collate([o]))
            act_ms = 1000 * (time.time() - t0) / 200
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        mt = PhaseNet(n_vocab, d=d, layers=L, heads=h, enc=4, offer=True, play=True).to(dev).train()
        opt = torch.optim.Adam(mt.parameters(), 3e-4)
        B = 256
        batches = [decs[i:i + B] for i in range(0, len(decs) - B + 1, B)] or [decs]
        for b in batches[:1]:
            lg, v = mt(*collate(b, dev)); (lg.logsumexp(-1).mean() + v.pow(2).mean()).backward(); opt.zero_grad()
        if dev == "cuda":
            torch.cuda.synchronize()
        t0, k = time.time(), 0
        while time.time() - t0 < 10:
            for b in batches:
                lg, v = mt(*collate(b, dev))
                (lg.logsumexp(-1).mean() + v.pow(2).mean()).backward(); opt.step(); opt.zero_grad(); k += len(b)
        if dev == "cuda":
            torch.cuda.synchronize()
        train_dps = k / (time.time() - t0)
        rows.append((name, d, L, h, params, act_ms, train_dps))
        print(f"{name:3s} d {d} layers {L} heads {h}: {params / 1e6:.2f}M params; acting {act_ms:.2f} ms/decision "
              f"(batch 1, 1 thread; game {game_ms:.1f} ms/move); training {train_dps:,.0f} decisions/s on {dev}",
              flush=True)
    out = os.path.join(a.data, "..", "size_probe.json")
    json.dump({"game_ms_per_move": game_ms, "device": dev,
               "sizes": [dict(zip(("name", "d", "layers", "heads", "params", "act_ms", "train_dps"), r)) for r in rows]},
              open(out, "w"), indent=1)
    print("wrote", os.path.abspath(out))


if __name__ == "__main__":
    main()
