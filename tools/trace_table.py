#!/usr/bin/env python3
"""The weights archive's trace table: one row per row of docs/ledger.csv, with the files each outcome was measured on,
as the record names them (weights/archive/trace_spec.toml), what gets published, and covered / not covered by the
rule in weights/archive/COVERAGE.md.

  build                      ledger + spec -> weights/archive/trace.csv (no file is opened but those two)
  check --work DIR           every named file: exists, sha256, the round or hash the record gives, eval files' own
        [--manifest FILE]    header (run.weights) against the table, git refs public, release files there; in the
                             archive's manifest (SHA256SUMS or MANIFEST) if one is given. Writes the publish list
                             (files.csv) and the missing files (missing.txt) beside the table. Exit 1 on a failed check.

The weights and eval-file lists of the archive are files.csv's rows marked archive: nothing is added by hand.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCH = os.path.join(ROOT, "weights", "archive")
LEDGER = os.path.join(ROOT, "docs", "ledger.csv")
SPEC = os.path.join(ARCH, "trace_spec.toml")
TABLE = os.path.join(ARCH, "trace.csv")
FILES = os.path.join(ARCH, "files.csv")
MISSING = os.path.join(ARCH, "missing.txt")
LEDGER_AT = "5d0ea41"

COLS = ["n", "type", "id", "outcome", "record", "section", "checkpoint", "checkpoint_source", "eval_inputs",
        "eval_source", "code_commit", "code_source", "found_not_named", "published", "verdict", "why_not", "rerunnable",
        "note", "key"]

NOT_OURS = "not published: not ours ({}), public only in its own project"
GAME = {
    "saves": "not published: save file (the moves of a whole save: game files are out of this archive, 2027-01-01)",
    "games": "not published: training games (game files are out of this archive, 2027-01-01)",
    "teach": "not published: teacher games (the teacher's own play: game files; regenerable with reproduce/*/teach*.py)",
}


def row_type(r):
    if r["outcome_corrected"] in ("hit", "miss", "partial"):
        return "outcome"
    if r["counts_as_prediction"] == "yes":
        return "prediction"
    c = r["counts_as_prediction"].lower()
    if any(w in c for w in ("decision rule", "requirement", "design interview")):
        return "registration"
    return "other"


def parse_ref(s):
    """'work:runs/v6g/best.pt#round=660#sha256=44..' -> (kind, path, ref, {checks})"""
    parts = s.split("#")
    head, checks = parts[0], dict(p.split("=", 1) for p in parts[1:])
    kind, rest = head.split(":", 1)
    ref = None
    if kind == "repo":
        rest, ref = rest.rsplit("@", 1)
    return kind, rest, ref, checks


def publish_of(s):
    kind, path, ref, _ = parse_ref(s)
    if kind == "teacher":
        return NOT_OURS.format(path.split(" (")[0])
    if kind == "repo":
        return f"already public: git {ref}"
    if kind == "release":
        return "already public: GitHub release"
    # work folder
    if path.startswith("saves/"):
        return GAME["saves"]
    if re.match(r"runs/[^/]+/games/", path):
        return GAME["games"]
    if path.startswith("teach") or path.startswith("bell_f1c"):
        return GAME["teach"]
    if path.endswith(".pt"):
        return "archive: export (tensors bit-identical, optimizer and local paths dropped)"
    return "archive: scrubbed (local paths replaced, every line kept)"


def is_public(p):
    return p.startswith("archive") or p.startswith("already public")


def build():
    rows = list(csv.DictReader(open(LEDGER, newline="", encoding="utf-8")))
    spec = tomllib.load(open(SPEC, "rb"))["g"]
    by_row = {}
    for g in spec:
        for n in g["rows"]:
            if n in by_row:
                sys.exit(f"spec: row {n} in two groups")
            by_row[n] = g
    out, types = [], {}
    for i, r in enumerate(rows, 1):
        t = row_type(r)
        types[t] = types.get(t, 0) + 1
        rec = {c: "" for c in COLS}
        rec.update(n=i, type=t, id=r["id"], outcome=r["outcome_corrected"], key=r["key"],
                   record=r["outcome_where"] or r["file"])
        if t != "outcome":
            if i in by_row:
                sys.exit(f"spec: row {i} is {t}, not an outcome")
            rec["verdict"] = "n/a"
            rec["why_not"] = {"prediction": "no result claimed (ungraded, void or withdrawn)",
                              "registration": "a rule or requirement, no result",
                              "other": "not scored (duplicate, projection or chat-only)"}[t]
            out.append(rec)
            continue
        g = by_row.get(i)
        if g is None:
            sys.exit(f"spec: outcome row {i} ({r['key'][:80]}) has no group")
        why = []
        ck, ev = g.get("ckpt", []), g.get("evals", [])
        ck_txt = list(ck)
        if g.get("ckpt_unrecorded"):
            ck_txt.append("file unrecorded: " + g["ckpt_unrecorded"])
            why.append("a checkpoint is unrecorded")
        if g.get("ckpt_none"):
            ck_txt.append("none: " + g["ckpt_none"])
        if not ck and not g.get("ckpt_none") and not g.get("ckpt_unrecorded"):
            sys.exit(f"spec: row {i} says nothing about its checkpoint")
        ev_txt = list(ev)
        if g.get("evals_unrecorded"):
            ev_txt.append("file unrecorded: " + g["evals_unrecorded"])
            why.append("an eval input is unrecorded")
        if not ev and not g.get("evals_unrecorded"):
            sys.exit(f"spec: row {i} says nothing about its eval inputs")
        pubs = []
        for f in ck + ev:
            p = publish_of(f)
            pubs.append(f"{f.split('#')[0]} -> {p}")
            if not is_public(p):
                why.append(p.split(": ", 1)[1].split(" (")[0] + f": {f.split('#')[0]}")
        commit = g.get("commit", "")
        if commit == "outcome":
            commit = r["outcome_commit"]
        if commit == "provenance":
            pts = [c for c in ck if c.split("#")[0].endswith(".pt")]
            if pts:
                commit = "provenance of " + ", ".join(c.split("#")[0] for c in pts)
            else:
                commit = ""
                g = dict(g, commit_unrecorded="an in-run eval, but no weights file is named to read the run's commit from")
        if not commit:
            why.append("code commit unrecorded")
        rec.update(section=g["section"], checkpoint=" ; ".join(ck_txt), checkpoint_source=g.get("ckpt_src", ""),
                   eval_inputs=" ; ".join(ev_txt), eval_source=g.get("evals_src", ""),
                   code_commit=commit or ("unrecorded: " + g.get("commit_unrecorded", "")),
                   code_source=g.get("commit_src", ""), found_not_named=" ; ".join(g.get("found", [])),
                   published=" | ".join(pubs), rerunnable=g.get("rerunnable", ""), note=g.get("note", ""))
        rec["verdict"] = "covered" if not why else "not covered"
        rec["why_not"] = " ; ".join(dict.fromkeys(why))
        out.append(rec)
    with open(TABLE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(out)
    oc = [o for o in out if o["type"] == "outcome"]
    cov = sum(o["verdict"] == "covered" for o in oc)
    print(f"{len(out)} rows ({', '.join(f'{k} {v}' for k, v in sorted(types.items()))}); "
          f"outcomes covered {cov} of {len(oc)} -> {os.path.relpath(TABLE, ROOT)}")


# ---------------------------------------------------------------- check
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def remote_refs():
    r = git("ls-remote", "origin")
    return {l.split("\t")[1] for l in r.stdout.splitlines() if "\t" in l}, r.returncode == 0


def ref_public(ref, refs):
    if f"refs/tags/{ref}" in refs or f"refs/heads/{ref}" in refs:
        return True
    full = git("rev-parse", "--verify", "-q", ref + "^{commit}").stdout.strip()
    if not full:
        return False
    return bool(git("branch", "-r", "--contains", full).stdout.strip()) or bool(
        git("tag", "--contains", full).stdout.strip() and any(
            f"refs/tags/{t}" in refs for t in git("tag", "--contains", full).stdout.split()))


def ckpt_round(p):
    import torch
    ck = torch.load(p, map_location="cpu", weights_only=False)
    return ck.get("iteration") if isinstance(ck, dict) else None


def tensor_hash(p):
    """sha256 over the model's tensors (names and bytes): equal for a checkpoint and its export."""
    import torch
    ck = torch.load(p, map_location="cpu", weights_only=False)
    sd = ck
    if isinstance(ck, dict):  # training checkpoint: "model"; export (train/export_weights.py): "state_dict"
        for key in ("model", "state_dict"):
            if isinstance(ck.get(key), dict):
                sd = ck[key]
                break
    h = hashlib.sha256()
    n = 0
    for k in sorted(sd):
        v = sd[k]
        if hasattr(v, "detach"):
            v = v.detach().cpu().contiguous()
            h.update(k.encode()); h.update(str(v.dtype).encode()); h.update(str(tuple(v.shape)).encode())
            h.update(v.reshape(-1).view(torch.uint8).numpy().tobytes() if v.numel() else b"")
            n += 1
    if not n:
        raise ValueError(f"{p}: no tensors found")
    return h.hexdigest()


def release_index(dirs):
    """{tensor hash: 'tag/asset'} for every .pt under DIR/<tag>/."""
    idx = {}
    for d in dirs:
        for tag in sorted(os.listdir(d)):
            for f in sorted(glob.glob(os.path.join(d, tag, "*.pt"))):
                idx[tensor_hash(f)] = f"{tag}/{os.path.basename(f)}"
    return idx


def header_weights(p):
    """An eval_ladder file's line 1 names its weights: return the path under the work folder, or None."""
    try:
        with open(p, encoding="utf-8") as f:
            j = json.loads(f.readline())
        w = j.get("run", {}).get("weights", "")
    except Exception:
        return None
    m = re.search(r"balatro-work/(.+)$", w.replace("\\", "/"))
    return m.group(1) if m else None


def check(work, manifest, releases=()):
    rows = list(csv.DictReader(open(TABLE, newline="", encoding="utf-8")))
    spec = tomllib.load(open(SPEC, "rb"))["g"]
    refs, online = remote_refs()
    listed = set()
    if manifest:
        for l in open(manifest, encoding="utf-8"):
            listed.update(re.findall(r"\b[0-9a-f]{64}\b", l))
    rel_idx = release_index(releases) if releases else {}
    files, missing, fails = {}, [], []
    for g in spec:
        for s in g.get("ckpt", []) + g.get("evals", []):
            kind, path, ref, checks = parse_ref(s)
            if kind == "teacher":
                continue
            base = s.split("#")[0]
            if kind == "work":
                hits = sorted(glob.glob(os.path.join(work, path))) if any(c in path for c in "*?[") else (
                    [os.path.join(work, path)] if os.path.exists(os.path.join(work, path)) else [])
                if not hits:
                    missing.append(f"{base}  (rows {','.join(map(str, g['rows']))}): not in the work folder")
                    continue
                for h in hits:
                    rel = "work:" + os.path.relpath(h, work).replace(os.sep, "/")
                    if rel in files:
                        files[rel]["rows"] |= set(g["rows"])
                        continue
                    ent = {"file": rel, "rows": set(g["rows"]), "publish": publish_of(s), "note": []}
                    if os.path.isdir(h):
                        n = sum(len(fs) for _, _, fs in os.walk(h))
                        sz = sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(h) for x in fs)
                        ent.update(sha256="(folder)", bytes=sz, note=[f"folder, {n} files"])
                    else:
                        ent.update(sha256=sha256(h), bytes=os.path.getsize(h))
                        want = checks.get("sha256")
                        if want and not ent["sha256"].startswith(want):
                            ent["note"].append(f"sha256 is not the record's {want[:16]}")
                            missing.append(f"{base}  (rows {','.join(map(str, g['rows']))}): the file there is not "
                                           f"the one the record names (sha256 {ent['sha256'][:16]}, record {want[:16]})")
                        if "round" in checks and h.endswith(".pt"):
                            it = ckpt_round(h)
                            if str(it) != checks["round"]:
                                ent["note"].append(f"round {it}, record says {checks['round']}")
                                missing.append(f"{base}  (rows {','.join(map(str, g['rows']))}): round {it} here, "
                                               f"the record names round {checks['round']}: overwritten")
                        if any(x.startswith("sha256 is not") or x.startswith("round ") for x in ent["note"]):
                            ent["publish"] = "missing: the file there is not the one the record names"
                        elif h.endswith(".pt") and rel_idx:
                            th = tensor_hash(h)
                            ent["note"].append(f"tensors {th[:12]}")
                            if th in rel_idx:
                                ent["publish"] = f"already public: release {rel_idx[th]} (same tensors)"
                        if h.endswith(".jsonl"):
                            hw = header_weights(h)
                            named = [parse_ref(c)[1].split("#")[0] for c in g.get("ckpt", []) if c.startswith("work:")]
                            named += g.get("header_also", [])
                            if hw:
                                ent["note"].append(f"line 1 names {hw}")
                                if named and hw not in named:
                                    fails.append(f"{rel}: line 1 names {hw}, the table names {', '.join(named)} "
                                                 f"(rows {','.join(map(str, g['rows']))})")
                        if manifest and is_public(ent["publish"]) and ent["publish"].startswith("archive"):
                            ent["note"].append("in manifest" if ent["sha256"] in listed else "NOT in manifest")
                    files[rel] = ent
            elif kind == "repo":
                rel = f"repo:{path}@{ref}"
                ok = git("cat-file", "-e", f"{ref}:{path}").returncode == 0
                pub = ref_public(ref, refs) if online else None
                ent = files.setdefault(rel, {"file": rel, "rows": set(), "publish": publish_of(s), "note": [],
                                             "sha256": "", "bytes": ""})
                ent["rows"] |= set(g["rows"])
                if not ok:
                    missing.append(f"{rel}  (rows {','.join(map(str, g['rows']))}): not in git at {ref}")
                else:
                    kindp = git("cat-file", "-t", f"{ref}:{path}").stdout.strip()
                    if kindp == "blob":
                        blob = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{path}"], capture_output=True).stdout
                        ent["sha256"], ent["bytes"] = hashlib.sha256(blob).hexdigest(), len(blob)
                    else:
                        ent["sha256"] = "(folder in git)"
                ent["note"] = [{True: "ref is on the public repo", False: "ref NOT on the public repo",
                                None: "public repo not reachable: not checked"}[pub]]
                if pub is False:
                    fails.append(f"{rel}: {ref} is not on origin")
            elif kind == "release":
                tag, asset = path.split("/", 1)
                r = subprocess.run(["gh", "release", "view", tag, "--json", "assets"], capture_output=True, text=True,
                                   cwd=ROOT)
                ok = r.returncode == 0 and asset in r.stdout
                files.setdefault(path, {"file": s, "rows": set(g["rows"]), "publish": publish_of(s),
                                        "sha256": "", "bytes": "", "note": ["release asset there" if ok else
                                                                            "release asset NOT found"]})
                if not ok:
                    missing.append(f"{s}: not in release {tag}")
    # rule 3: the commit is named and on the public repo; rule 2: a named file that isn't there uncovers its rows
    bad_rows = {}
    for m in missing:
        rs = re.search(r"\(rows ([\d,]+)\)", m)
        for n in (rs.group(1).split(",") if rs else []):
            bad_rows.setdefault(n, []).append("missing: " + m.split("  (")[0])
    prov = {}
    by_row = {n: g for g in spec for n in g["rows"]}
    for r in rows:
        if r["type"] != "outcome":
            continue
        c = r["code_commit"]
        if c.startswith("unrecorded"):
            g = by_row[int(r["n"])]
            got = []
            for e in g.get("evals", []):
                kind, path, _, _ = parse_ref(e)
                fp = os.path.join(work, path)
                if kind == "work" and path.endswith(".json") and os.path.isfile(fp):
                    try:
                        cm = json.load(open(fp, encoding="utf-8")).get("commit")
                    except Exception:
                        cm = None
                    if cm:
                        got.append((path, cm))
            if not got:
                continue
            r["code_commit"] = " ; ".join(f"{cm} (the commit in {path})" for path, cm in got)
            r["why_not"] = " ; ".join(w for w in r["why_not"].split(" ; ") if w and w != "code commit unrecorded")
            if not r["why_not"]:
                r["verdict"] = "covered"
            c = got[0][1]
        if c.startswith("provenance of "):
            cs = []
            for f in c[len("provenance of "):].split(", "):
                kind, path, ref, _ = parse_ref(f)
                if kind == "work":
                    fp = os.path.join(work, path)
                    src = fp if os.path.exists(fp) else None
                else:
                    src = None
                    blob = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{path}"], capture_output=True).stdout
                    if blob:
                        import tempfile
                        t = tempfile.NamedTemporaryFile(suffix=".pt", delete=False)
                        t.write(blob); t.close(); src = t.name
                if src and src not in prov:
                    import torch
                    ckd = torch.load(src, map_location="cpu", weights_only=False)
                    prov[src] = ((ckd.get("provenance") or {}).get("commit") or "") if isinstance(ckd, dict) else ""
                cs.append(prov.get(src, "") if src else "")
            if not all(cs):
                bad_rows.setdefault(r["n"], []).append("provenance has no commit")
                continue
            r["code_commit"] = c + " = " + ", ".join(x[:9] for x in cs)
            commits = cs
        else:
            commits = [c]
        for x in commits:
            if online and not ref_public(x, refs):
                bad_rows.setdefault(r["n"], []).append(f"commit {x[:9]} not on the public repo")
    for r in rows:
        if r["n"] in bad_rows:
            r["verdict"] = "not covered"
            r["why_not"] = " ; ".join([w for w in r["why_not"].split(" ; ") if w] + bad_rows[r["n"]])
    with open(TABLE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    oc = [r for r in rows if r["type"] == "outcome"]
    print(f"after the check: outcomes covered {sum(r['verdict'] == 'covered' for r in oc)} of {len(oc)}")
    with open(FILES, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "publish", "sha256", "bytes", "rows", "note"])
        for e in sorted(files.values(), key=lambda e: e["file"]):
            w.writerow([e["file"], e["publish"], e["sha256"], e["bytes"],
                        " ".join(map(str, sorted(e["rows"]))), " ; ".join(e["note"])])
    with open(MISSING, "w", encoding="utf-8") as f:
        f.write("# Files the trace table names that are not there, or not the file the record names.\n")
        f.writelines(m + "\n" for m in missing)
    arch = [e for e in files.values() if e["publish"].startswith("archive")]
    size = sum(e["bytes"] for e in arch if isinstance(e["bytes"], int))
    print(f"{len(files)} named files: {len(arch)} to the archive ({size / 1e6:.1f} MB before export/scrub), "
          f"{sum(e['publish'].startswith('already') for e in files.values())} already public, "
          f"{sum(e['publish'].startswith('not published') for e in files.values())} not published; "
          f"{len(missing)} missing -> {os.path.relpath(MISSING, ROOT)}")
    for x in fails:
        print("FAIL", x)
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    c = sub.add_parser("check")
    c.add_argument("--work", required=True, help="chud's work folder (balatro-work)")
    c.add_argument("--manifest", help="the archive's SHA256SUMS or MANIFEST.md, once built")
    c.add_argument("--releases", default="", help="comma-separated folders holding <tag>/<asset>.pt of the repo's "
                   "GitHub releases; a named checkpoint with the same tensors is linked, not packed")
    a = ap.parse_args()
    if a.cmd == "build":
        build()
    else:
        rels = [os.path.expanduser(x) for x in a.releases.split(",") if x]
        sys.exit(check(os.path.expanduser(a.work), a.manifest, rels))


if __name__ == "__main__":
    main()
