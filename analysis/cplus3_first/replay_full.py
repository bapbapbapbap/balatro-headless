"""The full replay of a finished copy: cpp3-006's own 2,166 runs, then the copy's, in order on ONE new profile.
fast: visuals stripped, as it was played. full: the game's code untouched, the reference; about 4 times slower. Passes only with 0 mismatches and a full profile bar at the end. Needs the code of PR #190 (saves.bar).
  replay_full.py <c07|c08> <fast|full> [first N runs only]"""
import hashlib, os, sys, time
R = os.path.expanduser("~/balatro/cplus3-machine"); W = os.path.expanduser("~/balatro-work")
sys.path[:0] = [R + "/train", R + "/harness"]
import saves
WANT = {"cpp3-006": "f5e6fc1d969332d1a4dfb3d88d65579922e0e36682a450e1ab2dad18c6e4267c",
        "c07": "5e085ba6147ef682f5d7abc86da2056d3052701387eb105e014a9cade1ae4941",
        "c08": "bb8bdfabfcab0257127c0fda93e95bd23c9c4638399db0a4cf8935684328188a"}
name, how = sys.argv[1:3]; assert how in ("fast", "full"); first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
files = {"cpp3-006": W + "/saves/cplus3/cpp3-006.jsonl", name: f"{W}/cplus3-machine/finish/{name}.jsonl"}
for k, f in files.items():
    assert hashlib.sha256(open(f, "rb").read()).hexdigest() == WANT[k], f"{k}: not the file fingerprinted on 2026-12-23"
runs = [r for f in files.values() for r in saves.read(f)]; total = len(runs); runs = runs[:first] if first else runs
sim = saves.new_sim(os.path.expanduser("~/balatro/local/source"), runs[0], fast=how == "fast"); bad, t = 0, time.time()
for i, r in enumerate(runs, 1):
    d = saves.replay_run(sim, r)
    if d: bad += 1; print(f"{name} MISMATCH at run {i}: {d[:2]}", flush=True)
    if i % (10 if first else 100) == 0 or i == len(runs): print(f"{name} {i} of {total}, {bad} mismatches, {(time.time() - t) / 60:.1f} min", flush=True)
b = saves.bar(sim); full = all(b[k][0] == b[k][1] for k in b if k != "percent")
print(f"{name} ({how}): {len(runs)} of {total} runs replayed, {bad} mismatches, bar {b}: {'PASS' if full and not bad and len(runs) == total else 'NOT A PASS'}", flush=True)
