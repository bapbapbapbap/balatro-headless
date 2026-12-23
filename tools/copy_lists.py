"""The moments practice lists are drawn from (train/savelist.py draw; docs/hypotheses-cplusplus.md, 2026-12-23): what each of the 12
copies that finished cpp3-006 (docs/cplus3-first.md) still had open through its sticker play, by hours of play. Read only.

Jokers: a copy starts from the 39 Gold stickers of cpp3-006 and gets those it held at each Gold win. Collection: COLLECT, found by replaying
the runs that ticked it (exploratory, 2026-12-23), open until the copy's last collection run, when its log first says 340 of 340.

  python3 tools/copy_lists.py <cplus3-machine folder> > train/copy_lists.json
"""
import json
import os
import sys

COLLECT = {"c01": ["c_black_hole"], "c02": ["c_ankh"], "c03": ["c_ankh", "c_medium", "c_wraith"], "c04": ["c_ankh"], "c05": ["c_medium"],
           "c06": ["c_wraith"], "c07": ["bl_final_vessel"], "c12": ["c_ankh", "c_cryptid"]}


def moments(path, held, collect):
    """[[hours, jokers ticked at their end, collection open]]: the sticker play between one change of the list and the next."""
    runs = [(r["phase"], r["seconds"], r["jokers_held"] if r["progress"]["won"] and r["stake"] == 8 else None) for r in map(json.loads, open(path))]
    last = max((i for i, r in enumerate(runs) if r[0] == "collection"), default=-1)
    out, spent, still = [], 0.0, list(collect)
    for i, (phase, seconds, won) in enumerate(runs):
        if phase == "stickers":
            spent += seconds / 3600
        new = sorted(set(won or []) - held)
        closed = still and i == last
        if new or closed:
            if spent or new:
                out.append([round(spent, 5), new, still])
            held |= set(new)
            spent, still = 0.0, [] if closed else still
    return out + ([[round(spent, 5), [], still]] if spent else [])


def main():
    folder = sys.argv[1]
    start = json.load(open(os.path.join(folder, "cpp3-006.json")))["jokers_gold"]
    print(json.dumps({"start": sorted(start), "copies": {c: moments(os.path.join(folder, "finish", c + ".jsonl"), set(start), COLLECT.get(c, []))
                                                         for c in (f"c{n:02d}" for n in range(1, 13))}}, separators=(",", ":")).replace("]],", "]],\n"))


if __name__ == "__main__":
    main()
