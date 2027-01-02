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
FILES = os.path.join(ARCH, "files_v1.csv")
MISSING = os.path.join(ARCH, "missing_v1.txt")
FILES2 = os.path.join(ARCH, "files.csv")
MISSING2 = os.path.join(ARCH, "missing.txt")
SPEC2 = os.path.join(ARCH, "trace_spec_v2.toml")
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
    fails2 = check_v2(rows, spec, work, rel_idx, refs, online)
    return 1 if fails or fails2 else 0


# ---------------------------------------------------------------- rule v2 (COVERAGE-v2.md)
V2COLS = ["v2_checkpoint", "v2_eval_inputs", "v2_code_commit", "v2_evidence", "v2_published", "v2_verdict",
          "v2_why_not", "v2_mtime_only", "v2_class", "v21_not_evidential", "v21_class"]
ORDER = ["hash/round/git/teacher", "stored eval", "recomputed", "path+mtime only"]


def file_class(e):
    """A file's strongest evidence."""
    c = e["cls"]
    if any(x in c for x in ("hash", "round", "git", "teacher pin")):  # a release with the same tensors proves
        # the file is public, not that it is the file measured: it doesn't raise the class
        return "hash/round/git/teacher"
    if "stored eval" in c:
        return "stored eval"
    if "recomputed" in c:
        return "recomputed"
    return "path+mtime only"


def row_class(ents):
    """A covered row's class: the weakest of its files' strongest evidence."""
    if not ents:
        return "hash/round/git/teacher"
    return max((file_class(e) for e in ents), key=ORDER.index)
TEACHER_PINS = {
    "Balatro Lab": "commit 3e09d47ec3fa, pinned in reproduce/balatro_lab/README.md L4-5",
    "AnteZero": "commit 4fe07f771104 and model sha256 ea28506d...ffaef8, pinned in reproduce/antezero/README.md L4-6",
}
PINNED = ("hash", "round", "git", "teacher pin")


def publish_v2(s):
    kind, path, _, _ = parse_ref(s)
    if kind == "teacher":
        return "already public: teacher pinned by commit/hash (mirror in the release: pending chud's go)"
    if kind == "work" and path.startswith("saves/") and not path.endswith(".jsonl"):
        return "archive: scrubbed (local paths replaced, every line kept)"
    return publish_of(s)


def resolve_work(work, path):
    """The file(s) at path, or where they were moved (balatro-work/archive/)."""
    for p, moved in ((path, False), ("archive/" + path, True)):
        full = os.path.join(work, p)
        hits = sorted(glob.glob(full)) if any(c in p for c in "*?[") else ([full] if os.path.exists(full) else [])
        if hits:
            return hits, moved
    return [], False


def when(iso):
    from datetime import datetime
    return datetime.fromisoformat(iso)


def mtime_dt(p):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(os.path.getmtime(p), tz=timezone.utc)


def load_ck(p, cache):
    if p not in cache:
        import torch
        try:
            cache[p] = torch.load(p, map_location="cpu", weights_only=False)
        except Exception:
            cache[p] = None
    return cache[p]


def ck_round_commit(ck):
    """(iteration, commit) of a training checkpoint, or of an export (train/export_weights.py keeps them in
    'trained', where provenance is a string)."""
    if not isinstance(ck, dict):
        return None, ""
    if "trained" in ck and isinstance(ck["trained"], dict):
        t = ck["trained"]
        m = re.search(r"'commit': '([0-9a-f]{7,40})'", str(t.get("provenance", "")))
        return t.get("iteration"), (m.group(1) if m else "")
    return ck.get("iteration"), (ck.get("provenance") or {}).get("commit") or ""


def eval_lines(run_dir):
    """{round: eval dict} from a run's train.log ('[eval N] {...}') and metrics.jsonl."""
    out = {}
    tl = os.path.join(run_dir, "train.log")
    if os.path.isfile(tl):
        for l in open(tl, encoding="utf-8", errors="replace"):
            m = re.match(r"\[eval (\d+)\] (\{.*\})\s*$", l)
            if m:
                try:
                    out.setdefault(int(m.group(1)), (json.loads(m.group(2)), f"train.log: [eval {m.group(1)}]"))
                except ValueError:
                    pass
    mj = os.path.join(run_dir, "metrics.jsonl")
    if os.path.isfile(mj):
        for l in open(mj, encoding="utf-8", errors="replace"):
            try:
                j = json.loads(l)
            except ValueError:
                continue
            ev = j.get("eval")
            if isinstance(ev, dict) and isinstance(j.get("iteration"), int):
                out.setdefault(j["iteration"], (ev, f"metrics.jsonl: iteration {j['iteration']}"))
    return out


def stored_eval(ck, h, work):
    """('match'|'none'|'mismatch', evidence): the best_eval a checkpoint stores, against the eval its run logged
    at the checkpoint's own round."""
    b = ck.get("best_eval") if isinstance(ck, dict) else None
    it = ck.get("iteration") if isinstance(ck, dict) else None
    if b is None or b == -1 or it is None:
        return "none", "no eval value stored in the checkpoint"
    evs = eval_lines(os.path.dirname(h))
    if it not in evs:
        return "none", f"stores best_eval {b} at round {it}; its run logs no eval at round {it}"
    ev, where = evs[it]
    nums = {k: v for k, v in ev.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    hit = [k for k, v in nums.items() if v == b]
    if hit:
        return "match", f"stores best_eval {b}; {where} has {hit[0]} {nums[hit[0]]}"
    return "mismatch", f"stores best_eval {b}; {where} has blinds_mean {nums.get('blinds_mean')}"


def recomputed(rel):
    """(claims, mismatches, evidence) of a file in weights/archive/recompute.csv (tools/recompute.py), by the path the
    record names; (0, 0, "") if no number of the record is computed from it."""
    global _RECOMP
    if "_RECOMP" not in globals():
        _RECOMP = {}
        p = os.path.join(ARCH, "recompute.csv")
        for r in (csv.DictReader(open(p, encoding="utf-8")) if os.path.exists(p) else []):
            for f in r["files"].split():
                n, bad, docs = _RECOMP.get(f, (0, 0, set()))
                _RECOMP[f] = (n + 1, bad + (r["match"] != "yes"), docs | {f"{r['doc']} L{r['line']}"})
    rel = rel[len("archive/"):] if rel.startswith("archive/") else rel
    n, bad, docs = _RECOMP.get(rel, (0, 0, set()))
    if not n:
        return 0, 0, ""
    lines = sorted(docs, key=lambda d: (d.split(" L")[0], int(d.split(" L")[1])))
    return n, bad, (f"{n} number(s) of the record recomputed from its per-game lines, "
                    + ("all match at the record's precision" if not bad else f"{bad} don't match") + " ("
                    + ", ".join(lines[:4]) + (", ..." if len(lines) > 4 else "") + "; recompute.csv)")


def pin(s, T, work, rel_idx, cache):
    """One v2 entry -> list of {file, ok, cls, ev, publish, sha256, bytes, commit}."""
    kind, path, ref, checks = parse_ref(s)
    if kind == "teacher":
        key = next((k for k in TEACHER_PINS if path.startswith(k)), None)
        return [{"file": s, "ok": bool(key), "cls": "teacher pin" if key else "unpinned",
                 "ev": TEACHER_PINS.get(key, "no pin in the repo"), "publish": publish_v2(s), "sha256": "",
                 "bytes": "", "commit": ""}]
    if kind == "repo":
        blob = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{path}"], capture_output=True).stdout
        e = {"file": f"repo:{path}@{ref}", "ok": bool(blob), "cls": "git", "publish": publish_v2(s),
             "ev": f"in git at {ref}" if blob else f"not in git at {ref}", "sha256": "", "bytes": "", "commit": ""}
        t = git("cat-file", "-t", f"{ref}:{path}").stdout.strip()
        if blob and t == "blob":
            e["sha256"], e["bytes"] = hashlib.sha256(blob).hexdigest(), len(blob)
            if path.endswith(".pt"):
                import tempfile
                tf = tempfile.NamedTemporaryFile(suffix=".pt", delete=False)
                tf.write(blob); tf.close()
                ck = load_ck(tf.name, cache)
                it, e["commit"] = ck_round_commit(ck)
                if "round" in checks:
                    if str(it) == checks["round"]:
                        e["ev"] += f"; iteration {it} (round)"
                    else:
                        e["ok"], e["ev"] = False, f"iteration {it}, the measurement gives {checks['round']}"
        return [e]
    hits, moved = resolve_work(work, path)
    if not hits:
        return [{"file": s.split("#")[0], "ok": False, "cls": "missing", "ev": "not in the work folder (nor archive/)",
                 "publish": "missing", "sha256": "", "bytes": "", "commit": ""}]
    out = []
    for h in hits:
        rel = "work:" + os.path.relpath(h, work).replace(os.sep, "/")
        e = {"file": rel, "ok": True, "cls": "", "ev": "", "publish": publish_v2(s), "commit": ""}
        if os.path.isdir(h):
            e.update(sha256="(folder)", bytes=sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(h)
                                                   for x in fs))
        else:
            e.update(sha256=sha256(h), bytes=os.path.getsize(h))
        evs, cls = [], []
        if moved:
            evs.append("moved to archive/")
        if "sha256" in checks:
            if e["sha256"].startswith(checks["sha256"]):
                cls.append("hash"); evs.append(f"sha256 {checks['sha256'][:16]} as the record gives")
            else:
                e["ok"] = False; evs.append(f"sha256 {e['sha256'][:16]} is not the record's {checks['sha256'][:16]}")
        if h.endswith(".pt"):
            ck = load_ck(h, cache)
            if isinstance(ck, dict):
                it, e["commit"] = ck_round_commit(ck)
                if "round" in checks:
                    if str(it) == checks["round"]:
                        cls.append("round"); evs.append(f"iteration {it} = the measured round")
                    else:
                        e["ok"] = False; evs.append(f"iteration {it}, the measurement gives {checks['round']}")
                if "meta" in checks:
                    mv = ck.get("model_version")
                    if mv == checks["meta"]:
                        cls.append("round"); evs.append(f"model_version {mv} (the export's own field)")
                    else:
                        e["ok"] = False; evs.append(f"model_version {mv}, expected {checks['meta']}")
            if rel_idx:
                th = tensor_hash(h)
                if th in rel_idx:
                    e["publish"] = f"already public: release {rel_idx[th]} (same tensors)"
                    evs.append(f"same tensors as release {rel_idx[th]}")
        if "line" in checks:
            lines = open(h, encoding="utf-8", errors="replace").read().splitlines()
            for rx in checks["line"].split("&&"):
                hit = next((i for i, l in enumerate(lines, 1) if re.search(rx, l)), None)
                if hit:
                    cls.append("round"); evs.append(f"line {hit} matches /{rx}/")
                else:
                    e["ok"] = False; evs.append(f"no line matches /{rx}/")
        if not h.endswith(".pt") and os.path.isfile(h):
            nrc, bad, evr = recomputed(rel[len("work:"):])
            if nrc and not bad:
                cls.append("recomputed"); evs.append(evr)
                e["ok"] = True  # the content is the measured content, whatever the file's time
            elif nrc:
                evs.append(evr)
        if not cls:  # nothing else pins it (a recomputed file needs no time: its content is the measured content)
            if mtime_dt(h) <= T:
                cls.append("path+mtime"); evs.append(f"modified {mtime_dt(h):%Y-%m-%d %H:%M}Z, before the result "
                                                     f"({T:%Y-%m-%d %H:%M})")
                if h.endswith(".pt"):
                    st, sev = stored_eval(load_ck(h, cache), h, work)
                    evs.append(sev)
                    if st == "match":
                        cls.append("stored eval")
                    elif st == "mismatch":
                        e["ok"] = False; cls.append("stored eval MISMATCH")
                    else:
                        e["stored"] = "none"
            elif e["ok"]:
                e["ok"] = False; cls.append("unpinned")
                evs.append(f"modified {mtime_dt(h):%Y-%m-%d %H:%M}Z, after the result ({T:%Y-%m-%d %H:%M}): "
                           f"may be overwritten")
        e["cls"] = "+".join(dict.fromkeys(c for c in cls if c)) or ("unpinned" if not e["ok"] else "")
        e["ev"] = "; ".join(evs)
        if not e["ok"]:
            e["publish"] = "missing: " + e["ev"] if "iteration" in e["ev"] or "sha256" in e["ev"] else e["publish"]
        out.append(e)
    return out


def record_numbers(where):
    """The numbers (2 digits or more, or with a decimal point) on the record's line(s) for a result."""
    m = re.match(r"(docs/\S+) L(\d+)(?:-(\d+))?", where or "")
    if not m:
        return None
    text = open(os.path.join(ROOT, m[1]), encoding="utf-8").read().split("\n")
    line = " ".join(text[int(m[2]) - 1:int(m[3] or m[2])])
    nums = set()
    for t in re.findall(r"\d[\d,]*(?:\.\d+)?", line):
        t = t.rstrip(",")
        if len(t.replace(",", "").replace(".", "")) >= 2 or "." in t:
            nums |= {t, t.replace(",", "")}
    return nums


def section_numbers(section, files):
    """The record's numbers that tools/recompute.py computes from these files and that its result section reports."""
    m = re.match(r"(docs/\S+) L(\d+)-(\d+)", section or "")
    p = os.path.join(ARCH, "recompute.csv")
    if not m or not os.path.exists(p):
        return set()
    rels = {f[len("work:"):].removeprefix("archive/") for f in files}
    out = set()
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if r["doc"] == m[1] and int(m[2]) <= int(r["line"]) <= int(m[3]) and rels & set(r["files"].split()):
            t = r["recorded"].replace("−", "-").lstrip("+-")
            if len(t.replace(",", "").replace(".", "")) >= 2 or "." in t:
                out |= {t, t.replace(",", "")}
    return out


def not_evidential(ents, where, work, section=""):
    """Addendum v2.1 (COVERAGE-v2.1.md): named files that hold none of the numbers the result reports, when the
    result's other files pin everything such a file would: the weights (every checkpoint pinned by more than its
    time: hash, round, git, release, stored eval) and the seeds and date (a per-game file recomputed to the record)."""
    nums = record_numbers(where)
    if nums is None:
        return []
    nums |= section_numbers(section, [e["file"] for _, e in ents])
    cks = [e for _, e in ents if e["file"].endswith(".pt")]
    if any(file_class(e) == "path+mtime only" for e in cks):
        return []
    if not any("recomputed" in e["cls"] for _, e in ents):
        return []
    out = []
    for _, e in ents:
        if e["file"].endswith(".pt") or "recomputed" in e["cls"] or not e["file"].startswith("work:"):
            continue
        p = os.path.join(work, e["file"][len("work:"):])
        if not os.path.isfile(p):
            continue
        text = open(p, encoding="utf-8", errors="replace").read()
        held = sorted(t for t in nums if re.search(r"(?<![\d.:])" + re.escape(t) + r"(?![\d:])", text))  # not in a clock time
        if not held:
            out.append((e["file"], "holds none of the result's numbers; weights pinned by the checkpoint(s), seeds and "
                                   "date by the recomputed per-game file(s)"))
    return out


def check_v2(rows, spec, work, rel_idx, refs, online):
    led = list(csv.DictReader(open(LEDGER, newline="", encoding="utf-8")))
    spec2 = {g["first"]: g for g in tomllib.load(open(SPEC2, "rb"))["g"]}
    by_row = {n: g for g in spec for n in g["rows"]}
    cache, files, missing, fails = {}, {}, [], []
    mtime_rows = 0
    for r in rows:
        for c in V2COLS:
            r.setdefault(c, "")
        if r["type"] != "outcome":
            r["v2_verdict"] = "n/a"
            continue
        n = int(r["n"])
        g = by_row[n]
        g2 = spec2.get(g["rows"][0], {})
        if led[n - 1]["outcome_date"]:
            T = when(led[n - 1]["outcome_date"])
        else:  # a form's result: the result is result.json itself, written when it was scored
            rj = os.path.join(work, parse_ref(next(e for e in g["evals"] if e.endswith("result.json")))[1])
            T = mtime_dt(rj)
        why, ents = [], []
        # checkpoint
        if "v2_ckpt" in g2:
            cks = g2["v2_ckpt"]
        else:
            cks = g.get("ckpt", [])
            if g.get("ckpt_unrecorded"):
                why.append("a checkpoint is unrecorded")
        # eval inputs
        if "v2_evals" in g2:
            evs = g2["v2_evals"]
            if g2.get("v2_evals_unrecorded"):
                why.append("an eval input is unrecorded")
        else:
            evs = g.get("evals", [])
            if g.get("evals_unrecorded"):
                why.append("an eval input is unrecorded")
        for s in cks + evs:
            for e in pin(s, T, work, rel_idx, cache):
                ents.append((s in cks, e))
        for is_ck, e in ents:
            if not e["ok"]:
                why.append(("checkpoint " if is_ck else "eval input ") + e["cls"] + f": {e['file']}")
                missing.append(f"{e['file']}  (row {n}): {e['ev']}")
            elif not is_public(e["publish"]):
                why.append(e["publish"].split(": ", 1)[1].split(" (")[0] + f": {e['file']}")
            f = files.setdefault(e["file"], dict(e, rows=set()))
            f["rows"].add(n)
        # commit
        mode = g2.get("v2_commit") or g.get("commit", "")
        if mode == "provenance":
            mode = "ckpt"
        commits, cev = [], ""
        if mode == "ckpt":
            got = [(e["file"], e["commit"]) for is_ck, e in ents if is_ck and e["file"].endswith(".pt") and e["ok"]]
            if got and all(c for _, c in got):
                commits = sorted({c for _, c in got})
                cev = "inside " + ", ".join(f for f, _ in got) + ": provenance.commit"
        elif mode.startswith("json:") or mode.startswith("provjson:"):
            fp = os.path.join(work, parse_ref(mode.split(":", 1)[1])[1])
            if os.path.isfile(fp) and mtime_dt(fp) <= T:
                c = json.load(open(fp, encoding="utf-8")).get("commit")
                if c:
                    commits, cev = [c], f"{mode.split(':', 1)[1]}: \"commit\" (modified {mtime_dt(fp):%Y-%m-%d}, before the result)"
        elif mode == "outcome":
            commits, cev = [led[n - 1]["outcome_commit"]], "the record: \"this commit\""
        elif re.fullmatch(r"[0-9a-f]{7,40}", mode or ""):
            commits, cev = [mode], "the record names it"
        if not commits and "(the commit in " in r["code_commit"]:
            commits, cev = [r["code_commit"].split()[0]], r["code_commit"].split(" ", 1)[1].strip("()")
        if not commits:
            why.append("code commit unrecorded")
        for c in commits:
            if online and not ref_public(c, refs):
                why.append(f"commit {c[:9]} not on the public repo")
        r["v2_checkpoint"] = " ; ".join(cks) if cks else ("none: " + g["ckpt_none"] if g.get("ckpt_none")
                                                         else "file unrecorded: " + g.get("ckpt_unrecorded", ""))
        r["v2_eval_inputs"] = " ; ".join(evs) + ((" ; file unrecorded: " + (g2.get("v2_evals_unrecorded")
                                                   or g.get("evals_unrecorded", ""))) if (
            ("v2_evals" in g2 and g2.get("v2_evals_unrecorded")) or ("v2_evals" not in g2 and g.get("evals_unrecorded"))) else "")
        r["v2_code_commit"] = (", ".join(commits) + f" ({cev})") if commits else "unrecorded"
        r["v2_evidence"] = " | ".join(f"{e['file']}: {e['cls']} ({e['ev']})" for _, e in ents) + (
            f" | by: {g2['v2_by']}" if g2.get("v2_by") else "")
        r["v2_published"] = " | ".join(f"{e['file']} -> {e['publish']}" for _, e in ents)
        r["v2_verdict"] = "covered" if not why else "not covered"
        r["v2_why_not"] = " ; ".join(dict.fromkeys(why))
        mt = [e["file"] for _, e in ents if e["ok"] and e["cls"] == "path+mtime"]
        r["v2_mtime_only"] = " ; ".join(mt)
        if r["v2_verdict"] == "covered" and mt:
            mtime_rows += 1
        r["v2_class"] = row_class([e for _, e in ents]) if r["v2_verdict"] == "covered" else ""
        nne = not_evidential(ents, led[n - 1]["outcome_where"], work, r["section"])
        r["v21_not_evidential"] = " ; ".join(f"{f}: {why}" for f, why in nne)
        skip = {f for f, _ in nne}
        r["v21_class"] = row_class([e for _, e in ents if e["file"] not in skip]) if r["v2_verdict"] == "covered" else ""
    with open(TABLE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS + V2COLS)
        w.writeheader()
        w.writerows(rows)
    with open(FILES2, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "publish", "pin", "sha256", "bytes", "rows", "evidence"])
        for e in sorted(files.values(), key=lambda e: e["file"]):
            w.writerow([e["file"], e["publish"] if e["ok"] else "missing/unpinned: " + e["publish"], e["cls"],
                        e["sha256"], e["bytes"], " ".join(map(str, sorted(e["rows"]))), e["ev"]])
    with open(MISSING2, "w", encoding="utf-8") as f:
        f.write("# Rule v2: named files that are not there, or not pinned (COVERAGE-v2.md).\n")
        f.writelines(m + "\n" for m in dict.fromkeys(missing))
    oc = [r for r in rows if r["type"] == "outcome"]
    ok = [e for e in files.values() if e["ok"]]
    print(f"rule v2: outcomes covered {sum(r['v2_verdict'] == 'covered' for r in oc)} of {len(oc)} "
          f"(v1: {sum(r['verdict'] == 'covered' for r in oc)}); {mtime_rows} covered rows rest on a path+mtime")
    print("v2 pins of the files matched: " + ", ".join(f"{k} {v}" for k, v in sorted(
        __import__("collections").Counter(e["cls"] for e in ok).items())))
    cov = [r for r in oc if r["v2_verdict"] == "covered"]
    print(f"HEADLINE covered = {len(cov)} (v2; v1 {sum(r['verdict'] == 'covered' for r in oc)}): " + ", ".join(
        f"{k} {sum(r['v2_class'] == k for r in cov)}" for k in ORDER))
    print(f"HEADLINE v2 + addendum v2.1: covered = {len(cov)}: " + ", ".join(
        f"{k} {sum(r['v21_class'] == k for r in cov)}" for k in ORDER))
    v1 = [r for r in oc if r["verdict"] == "covered"]
    print(f"HEADLINE v1: covered = {len(v1)} (their classes under v2: " + ", ".join(
        f"{k} {sum(r['v2_class'] == k for r in v1)}" for k in ORDER) + f"; not covered under v2 {sum(not r['v2_class'] for r in v1)})")
    pts = [e for e in files.values() if e["file"].endswith(".pt") and "path+mtime" in e["cls"]]
    print(f"path+mtime checkpoints: {len(pts)}; stored eval matches {sum('stored eval' in e['cls'] and 'MISMATCH' not in e['cls'] for e in pts)}, "
          f"no stored value to compare {sum(e.get('stored') == 'none' for e in pts)}, "
          f"mismatches {sum('MISMATCH' in e['cls'] for e in pts)}")
    for e in pts:
        print(f"   {e['file']}: {e['cls']} ({e['ev'].split('; ')[-1]})")
    return fails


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
