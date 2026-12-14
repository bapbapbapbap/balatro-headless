"""What it takes to unlock each center a save's profile still locks: the game's own unlock_condition for each key
(G.P_CENTERS[k].unlock_condition) and its unlock text (G.localization), read from the game's code. A read for the
Completionist++ save's phase 2 (docs/hypotheses-v7.md, 2026-12-14 results): no sticker reward reaches a locked joker.

  python3 tools/unlock_conditions.py --src ~/balatro/local/source --profile saves/cplus1_profile.json [--out FILE]
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))


def text(lines, cond):
    """The unlock text with the game's #n# placeholders filled from the condition's extra, as far as it can."""
    extra = cond.get("extra")
    vals = list(extra.values()) if isinstance(extra, dict) else [extra]
    out = []
    for line in lines or []:
        for i, v in enumerate(vals, 1):
            if not isinstance(v, (dict, list)):
                line = line.replace(f"#{i}#", str(v))
        out.append(line)
    return " ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--profile", required=True, help="tools/save_profile.py output")
    ap.add_argument("--out")
    a = ap.parse_args()
    from env import BalatroEnv, to_py
    env = BalatroEnv(a.src, save_mode=True)
    G = env.lua.globals().G
    locked = json.load(open(a.profile))["locked"]
    rows = []
    for st in sorted(locked):
        for k in locked[st]:
            c = G.P_CENTERS[k]
            cond = to_py(c.unlock_condition) or {}
            try:
                desc = to_py(G.localization.descriptions[c.set][k]) or {}
            except Exception:  # noqa: BLE001  (localization not loaded: the raw condition still prints)
                desc = {}
            name = (desc or {}).get("name", k)
            unlock = text((desc or {}).get("unlock"), cond)
            rows.append({"set": st, "key": k, "name": name, "condition": cond, "unlock_text": unlock,
                         "requires": to_py(c.requires)})
            print(f"{st:<8} {name:<18} {json.dumps(cond, sort_keys=True)}\n{'':<9}{unlock}"
                  + (f"  (requires {to_py(c.requires)})" if c.requires else ""))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
