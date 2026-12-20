"""Checks docs/ledger.csv against the record, and prints its summary (decision record 0004).

  python3 tools/ledger_check.py            # check, then the summary
  python3 tools/ledger_check.py --quiet    # check only

Checks: keys unique; every statement, rule and outcome quote is an exact substring (whitespace-normalized) of the
file it cites (V1-V4's outcome: of docs/hypotheses-v6.md at tag archive-branch-growth-options); outcomes are one of
0004's six; every void and ungraded row names a Transparent Changes entry that exists; outcome dates follow
registration dates; each row's Brier score matches its probability and outcome. Outcome quotes taken from an
experiment's result.json (not in the repo until its results section is written) are counted, not checked.
Prints ALL PASS or the failures, and exits 1 on any failure.
"""
import collections
import csv
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(REPO, "docs", "ledger.csv")
LOG = os.path.join(REPO, "docs", "transparent-changes.md")
OUTCOMES = {"hit", "miss", "partial", "ungraded", "void", "withdrawn"}
TAG_V = ("archive-branch-growth-options", "docs/hypotheses-v6.md")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def load():
    with open(LEDGER, newline="") as f:
        return list(csv.DictReader(f))


def check(rows):
    bad, skipped = [], 0
    texts = {}

    def text(path):
        if path not in texts:
            texts[path] = norm(open(os.path.join(REPO, path), encoding="utf-8").read())
        return texts[path]

    tagged = subprocess.run(["git", "-C", REPO, "show", f"{TAG_V[0]}:{TAG_V[1]}"], capture_output=True, text=True)
    tag_text = norm(tagged.stdout) if tagged.returncode == 0 else None
    log = open(LOG, encoding="utf-8").read()
    entries = set(re.findall(r"^## (TC-\d{3}) ", log, re.M))
    keys = collections.Counter(r["key"] for r in rows)
    bad += [f"{k}: key used {n} times" for k, n in keys.items() if n > 1]
    for r in rows:
        k = r["key"]
        src = text(r["file"])
        for col in ("statement", "rule"):
            if r[col] and norm(r[col]) not in src:
                bad.append(f"{k}: {col} is not in {r['file']}")
        q, w = r["outcome_quote"], r["outcome_where"]
        if q:
            if q.startswith("result.json:"):
                skipped += 1
            elif w.startswith("tag archive-branch-growth-options"):
                if tag_text is None:
                    bad.append(f"{k}: tag {TAG_V[0]} not fetched (git fetch origin tag {TAG_V[0]})")
                elif norm(q) not in tag_text:
                    bad.append(f"{k}: outcome_quote is not in {TAG_V[1]} at {TAG_V[0]}")
            else:
                m = re.match(r"(docs/[\w.-]+\.md) L\d+", w)
                where = m.group(1) if m else r["file"]
                if norm(q) not in text(where):
                    bad.append(f"{k}: outcome_quote is not in {where}")
        for col in ("outcome_as_recorded", "outcome_corrected"):
            if r[col] not in OUTCOMES:
                bad.append(f"{k}: {col} '{r[col]}' is not one of {sorted(OUTCOMES)}")
        tcs = r["transparent_changes"].split()
        if r["outcome_corrected"] in ("void", "ungraded") and not tcs:
            bad.append(f"{k}: {r['outcome_corrected']} with no Transparent Changes entry")
        bad += [f"{k}: names {t}, which docs/transparent-changes.md doesn't have" for t in tcs if t not in entries]
        if r["outcome_date"] and r["reg_date"] and r["outcome_date"] < r["reg_date"]:
            bad.append(f"{k}: outcome dated before registration")
        if r["brier_corrected"]:
            p, hit = float(r["probability"]), r["outcome_corrected"] == "hit"
            if abs(float(r["brier_corrected"]) - (p - hit) ** 2) > 1e-4:
                bad.append(f"{k}: brier_corrected doesn't match")
    return bad, skipped


def summary(rows):
    calls = [r for r in rows if r["counts_as_prediction"] == "yes"]
    out = collections.Counter(r["outcome_corrected"] for r in calls)
    print(f"Calls made: {len(calls)} (rows {len(rows)}; {len(rows) - len(calls)} not counted, each with its reason)")
    print("  " + ", ".join(f"{k} {out[k]}" for k in ("hit", "miss", "partial", "ungraded", "void", "withdrawn")))
    rec = collections.Counter(r["outcome_as_recorded"] for r in calls)
    print(f"  as each file grades them (void-as-scored rows keep their file's grade): hit {rec['hit']}, miss {rec['miss']}")
    for who in ("all", "Claude", "chud", "unstated"):
        rs = [r for r in calls if who == "all" or r["pred_by"] == who]
        g = [r for r in rs if r["outcome_corrected"] in ("hit", "miss")]
        p = [r for r in g if r["probability"]]
        hits = sum(r["outcome_corrected"] == "hit" for r in g)
        line = f"{who:>8}: calls {len(rs)}, graded {len(g)}, hits {hits}"
        if g:
            line += f" ({hits / len(g):.1%})"
        if p:
            b = sum((float(r["probability"]) - (r["outcome_corrected"] == "hit")) ** 2 for r in p) / len(p)
            line += f"; with a probability {len(p)}, Brier {b:.4f}"
        print(line)
    p = [r for r in calls if r["outcome_corrected"] in ("hit", "miss") and r["probability"]]
    print("By stated probability (n, mean stated, hit rate):")
    for lo, hi in ((0, .5), (.5, .7), (.7, .8), (.8, .9), (.9, 1.01)):
        b = [r for r in p if lo <= float(r["probability"]) < hi]
        if b:
            print(f"  {lo:.1f}-{min(hi, 1):.1f}: {len(b)}, {sum(float(r['probability']) for r in b) / len(b):.3f}, "
                  f"{sum(r['outcome_corrected'] == 'hit' for r in b) / len(b):.3f}")


def main():
    rows = load()
    bad, skipped = check(rows)
    for b in bad:
        print(b)
    print(f"ledger: {len(rows)} rows; {skipped} outcome quotes from a result.json not checked; "
          + ("ALL PASS" if not bad else f"{len(bad)} FAILED"))
    if "--quiet" not in sys.argv:
        summary(rows)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
