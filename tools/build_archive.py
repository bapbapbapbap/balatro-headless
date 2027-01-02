"""Builds the weights archive's zips from weights/archive/files.csv (rule v2's list; weights/archive/COVERAGE-v2.md).

Nothing is added by hand: every file in a zip is a files.csv line marked "archive: ...", read from the work folder.
- a checkpoint ("archive: export") goes in as its export (train/export_weights.py: tensors bit-identical, optimizer and
  local paths dropped), under the path the record names; the build checks every tensor against the source;
- any other file ("archive: scrubbed") goes in with every absolute local path rewritten: a path into the work folder
  as balatro-work/<the rest>, into a repo checkout as <repo>/<the rest>, anything else as its file name. Every line is
  kept; a JSON line that parsed before must parse after, to the same thing but for those strings.
One zip per run (runs/<run>/..., v4b_best_weights.pt with run-v4b), experiments.zip, and evals-<folder>.zip for the
eval files; each with MANIFEST.md (what it serves, each file's source and published sha256 and its v2 evidence),
SHA256SUMS and LICENSE. 00-record.zip holds the README, the trace table, files.csv, the two coverage rules, the
LICENSE and SHA256SUMS over every zip.

  python3 tools/build_archive.py --work ~/balatro-work --out OUTDIR --identifiers FILE
  python3 tools/build_archive.py --scan OUTDIR --identifiers FILE     (the identifier check alone)

The identifier check runs at the end of every build: each zip member, and inside each exported .pt (itself a zip)
every member, data.pkl first, is searched for the listed identifiers and for local-path traces. Any hit fails the
build, and the hit is reported without the identifier.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCH = os.path.join(ROOT, "weights", "archive")
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

COPYRIGHT = "Copyright (c) 2026 chud (bapbapbapbap)"
DATE = (2027, 1, 1, 0, 0, 0)  # every zip member's time, fixed (an export still records when it was made)
LICENSE = f"""MIT License

{COPYRIGHT}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""
LOCAL_PATH = re.compile(r"(?:(?<![\w/])(?:/home|/mnt|/root|/Users)/|(?<![A-Za-z])[A-Za-z]:(?:\\\\|\\|/)(?!/)|\\\\\\\\wsl|\\\\wsl)[^\s\"',;]*")
# Local-path traces. Written in two parts so this file itself passes the identifier check, whose list holds them too.
TRACES = tuple(a + b for a, b in ((b"/ho", b"me/"), (b"/m", b"nt/"), (b"C:", b"\\"), (b"C:", b"/"), (b"\\\\", b"wsl"),
                                  (b"wsl.local", b"host")))


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def scrub_path(m):
    p = m.group(0).replace("\\\\", "/").replace("\\", "/")
    for marker, label in (("/balatro-work/", "balatro-work/"),):
        if marker in p:
            return label + p.split(marker, 1)[1]
    m2 = re.search(r"/balatro/[^/]+/(.+)", p)
    if m2:
        return "<repo>/" + m2.group(1)
    return os.path.basename(p.rstrip("/")) or "<local path>"


def scrub_text(s):
    return LOCAL_PATH.sub(scrub_path, s)


def same_but_strings(a, b):
    """a and b are the same JSON value, except that strings may differ."""
    if isinstance(a, str) and isinstance(b, str):
        return True
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_but_strings(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same_but_strings(x, y) for x, y in zip(a, b))
    return a == b


def scrub_json(v):
    if isinstance(v, str):
        return scrub_text(v)
    if isinstance(v, list):
        return [scrub_json(x) for x in v]
    if isinstance(v, dict):
        return {scrub_text(k): scrub_json(x) for k, x in v.items()}
    return v


def scrub_file(src):
    """(scrubbed bytes, lines changed). A JSON line with a local path is rewritten as JSON (its strings scrubbed, the
    rest re-serialised the way the repo's tools write it); any other line as text. Lines without a path are kept
    byte for byte."""
    text = open(src, "rb").read().decode("utf-8")
    out, changed = [], 0
    for line in text.split("\n"):
        if not LOCAL_PATH.search(line):
            out.append(line)
            continue
        changed += 1
        try:
            j = json.loads(line)
        except ValueError:
            out.append(scrub_text(line))
            continue
        y = json.dumps(scrub_json(j))
        assert same_but_strings(j, json.loads(y)), f"{src}: a JSON line changed beyond its strings"
        out.append(y)
    return "\n".join(out).encode("utf-8"), changed


def export_pt(src, version, note):
    """(bytes of the export, tensor sha256, iteration). Tensors are checked one by one against the source."""
    import torch
    import export_weights
    from export_weights import build, check_metadata, public_provenance, _scrub
    assert export_weights.LOCAL_PATH.pattern == LOCAL_PATH.pattern, "export_weights and build_archive scrub paths differently"
    from trace_table import tensor_hash
    ck = torch.load(src, map_location="cpu", weights_only=False)
    if isinstance(ck, dict) and ck.get("format", "").startswith("balatro-headless-weights"):
        out = dict(ck)  # already an export: keep its tensors and fields, scrub its strings again
        out["note"] = scrub_text(out.get("note", ""))
        t = dict(out.get("trained", {}))
        if isinstance(t.get("provenance"), dict):
            t["provenance"] = public_provenance(t["provenance"])
        out["trained"] = _scrub(t)
        src_sd = ck["state_dict"]
    else:
        out = build(ck, version, note)
        src_sd = ck["model"]
    check_metadata(out)
    for k, v in src_sd.items():
        w = out["state_dict"][k]
        assert v.dtype == w.dtype and v.shape == w.shape and torch.equal(v.cpu(), w), f"{src}: tensor {k} differs"
    assert set(src_sd) == set(out["state_dict"]), f"{src}: tensor names differ"
    buf = io.BytesIO()
    torch.save(out, buf)
    b = buf.getvalue()
    tmp = io.BytesIO(b)
    back = torch.load(tmp, map_location="cpu", weights_only=True)  # loads as play.py loads it
    th_src = tensor_hash(src)
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as f:
        f.write(b)
    th_out = tensor_hash(f.name)
    os.unlink(f.name)
    assert th_src == th_out, f"{src}: tensor hash differs after export"
    return b, th_out, (out.get("trained") or {}).get("iteration"), back["model_version"]


def zip_name(rel):
    """rel: the path the record names (work folder relative, archive/ removed)."""
    a = rel.split("/")
    if a[0] == "runs":
        return f"run-{a[1]}"
    if rel == "v4b_best_weights.pt":
        return "run-v4b"
    if a[0] == "experiments":
        return "experiments"
    return f"evals-{a[0]}" if len(a) > 1 else "evals-top"


def write_zip(path, members):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in members:
            zi = zipfile.ZipInfo(name, DATE)
            zi.compress_type = zipfile.ZIP_STORED if name.endswith(".pt") else zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data)


# ---------------------------------------------------------------- the AnteZero mirror (chud, 2027-01-01)
ANTEZERO = {
    "url": "https://github.com/namecallfilter/antezero",
    "commit": "4fe07f771104a811ca8452efd4831b0dbf097e6e",
    "model": "antezero-v0.2.0.pt",
    "model_sha256": "ea28506dc6a7016b73e0f921c5fe2f1b25caab34b9e13e49d9aced9d89ffaef8",
    # left out: data taken from the game (the sweep of 2027-01-01: "@generated", "1.0.1o", "prototype", large literal
    # tables, asset files); everything else is the authors' own work
    "exclude": {"sim/src/data_gen.rs": "generated by sim/oracle/lua/gen_data.lua from the Balatro 1.0.1o prototypes: "
                                       "the game's own table of item keys, names, costs and rarities"},
}
ANTEZERO_CREDIT = """# AnteZero, mirrored as a teacher of balatro-headless

AnteZero is by namecallfilter, {url}, MIT License (LICENSE in this folder, the authors' own file, unchanged).
balatro-headless's v7 students learned from its games (the teacher credited in the repo's
`reproduce/antezero/README.md`). This is a copy of the repository at commit `{commit}`, with its model
`{model}` (sha256 `{model_sha256}`), so the teacher stays checkable if the original moves.

**One file is left out**, because it is data taken from the game, not the authors' work:
{excluded}

To rebuild it, with your own copy of the game (as the authors' own instructions in `sim/oracle/lua/gen_data.lua` say),
from `sim/`:

    cargo run --release -p oracle --bin ocli -- "(function() dofile(HARNESS_DIR..'/gen_data.lua'); return GEN() end)()" > src/data_gen.rs

Until it is rebuilt the simulator crate doesn't compile; the Python agent and the model file don't need it to be read.
Nothing else is changed. Not affiliated with LocalThunk or Playstack, nor with the authors of AnteZero, who didn't
review this copy.
"""


def antezero_zip(repo, model, out):
    """teacher-antezero.zip: the repository at the pinned commit (git archive) less the excluded files, the model, a
    CREDIT.md, a MANIFEST.md and SHA256SUMS."""
    import subprocess
    A = ANTEZERO
    assert subprocess.run(["git", "-C", repo, "cat-file", "-e", A["commit"]]).returncode == 0, "commit not in the clone"
    assert sha256_file(model) == A["model_sha256"], "the model is not the pinned one"
    names = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "--name-only", A["commit"]], capture_output=True,
                           text=True, check=True).stdout.split("\n")
    prefix = f"antezero-{A['commit'][:7]}/"
    members, rows = [], []
    for n in sorted(x for x in names if x):
        if n in A["exclude"]:
            continue
        b = subprocess.run(["git", "-C", repo, "show", f"{A['commit']}:{n}"], capture_output=True, check=True).stdout
        members.append((prefix + n, b))
    members.append((prefix + A["model"], open(model, "rb").read()))
    excluded = "\n".join(f"- `{k}`: {v}." for k, v in A["exclude"].items())
    members.append((prefix + "CREDIT.md", ANTEZERO_CREDIT.format(excluded=excluded, **A).encode()))
    md = ["# teacher-antezero", "", f"AnteZero at {A['url']}, commit `{A['commit']}`, and its model; MIT, by namecallfilter.",
          "See CREDIT.md. Left out:", excluded, "", "| file | sha256 |", "|---|---|"]
    md += [f"| `{n}` | `{sha256_bytes(b)}` |" for n, b in members]
    members.append(("MANIFEST.md", ("\n".join(md) + "\n").encode()))
    members.append(("SHA256SUMS", "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in members).encode()))
    p = os.path.join(out, "teacher-antezero.zip")
    write_zip(p, members)
    return ("teacher-antezero.zip", sha256_file(p), os.path.getsize(p), len(members) - 2)


def read_identifiers(path):
    return [ln.strip() for ln in open(path, encoding="utf-8") if ln.strip() and not ln.lstrip().startswith("#")]


# Path traces reviewed and kept, by zip: a teacher's own code, unchanged in the mirror, names the game's default Steam
# folder (generic, nobody's machine). Stripped before the trace search; identifiers are still searched in full.
REVIEWED = {"teacher-antezero.zip": [b"C:\\Program Files (x86)\\Steam\\steamapps\\common\\Balatro"]}


def scan_bytes(b, ids, traces=True, reviewed=()):
    """Hits of the listed identifiers and, unless traces is False, of local-path traces. Raw tensor storage
    (a .pt's data/N) is searched for identifiers only: 3-byte traces like 'C:/' occur there by chance."""
    low = b.lower()
    hits = [f"identifier #{i + 1}" for i, x in enumerate(ids) if x.lower().encode() in low]
    if traces:
        for r in reviewed:
            low = low.replace(r.lower(), b"")
        hits += [f"trace {t.decode(errors='replace')!r}" for t in TRACES if t.lower() in low]
    return hits


def scan(out, ids):
    """Every zip member, and every member inside each .pt member. Returns (members scanned, pt inner files, hits)."""
    n = npt = 0
    hits, reviewed = [], []
    for zf in sorted(os.listdir(out)):
        if not zf.endswith(".zip"):
            if os.path.isfile(os.path.join(out, zf)):
                n += 1
                hits += [f"{zf}: {h}" for h in scan_bytes(open(os.path.join(out, zf), "rb").read(), ids)]
            continue
        with zipfile.ZipFile(os.path.join(out, zf)) as z:
            for name in z.namelist():
                n += 1
                b = z.read(name)
                for h in scan_bytes(name.encode(), ids):
                    hits.append(f"{zf}:{name} (member name): {h}")
                if name.endswith(".pt"):
                    with zipfile.ZipFile(io.BytesIO(b)) as inner:
                        names = inner.namelist()
                        pkl = [x for x in names if x.endswith("data.pkl")]
                        assert pkl, f"{zf}:{name}: no data.pkl"
                        for x in pkl + [x for x in names if x not in pkl]:
                            npt += 1
                            storage = re.search(r"/data/\d+$", x) is not None
                            for h in scan_bytes(inner.read(x), ids, traces=not storage):
                                hits.append(f"{zf}:{name}/{x}: {h}")
                else:
                    rv = REVIEWED.get(zf, ())
                    if any(r.lower() in b.lower() for r in rv):
                        reviewed.append(f"{zf}:{name}")
                    for h in scan_bytes(b, ids, reviewed=rv):
                        hits.append(f"{zf}:{name}: {h}")
    for r in reviewed:
        print(f"reviewed, kept: {r}: the game's default Steam folder, in the authors' own code")
    return n, npt, hits


def build(work, out, ids, antezero=None):
    files = [e for e in csv.DictReader(open(os.path.join(ARCH, "files.csv"), encoding="utf-8"))
             if e["publish"].startswith("archive")]
    trace = list(csv.DictReader(open(os.path.join(ARCH, "trace.csv"), encoding="utf-8")))
    by_n = {r["n"]: r for r in trace}
    os.makedirs(out, exist_ok=True)
    zips = {}
    for e in files:
        src_rel = e["file"].split(":", 1)[1]
        rel = src_rel[len("archive/"):] if src_rel.startswith("archive/") else src_rel
        src = os.path.join(work, src_rel)
        assert sha256_file(src) == e["sha256"], f"{e['file']}: sha256 is not files.csv's (changed since the check)"
        z = zip_name(rel)
        rec = {"path": rel, "moved": src_rel != rel, "src_sha": e["sha256"], "bytes": int(e["bytes"]),
               "rows": e["rows"].split(), "pin": e["pin"], "evidence": e["evidence"]}
        if e["publish"].startswith("archive: export"):
            version = f"{z[4:] if z.startswith('run-') else z}-{os.path.splitext(os.path.basename(rel))[0]}"
            b, th, it, mv = export_pt(src, version, f"weights archive: {rel}, exported for the record")
            rec.update(data=b, how=f"export (tensors bit-identical; tensor sha256 {th}; iteration {it})", tensor=th)
        else:
            b, changed = scrub_file(src)
            rec.update(data=b, how=f"scrubbed ({changed} line(s) had a local path rewritten)" if changed else "as is")
        rec["pub_sha"] = sha256_bytes(rec["data"])
        zips.setdefault(z, []).append(rec)
        print(f"{z}: {rel}  {rec['how'][:60]}", flush=True)
    index = []
    for z, recs in sorted(zips.items()):
        rows = sorted({n for r in recs for n in r["rows"]}, key=int)
        md = [f"# {z}", "",
              "Part of the balatro-headless weights archive: the files a stranger needs to check the project's recorded",
              "results without the authors' machine. See 00-record.zip (README.md, trace.csv) for how the list was made.",
              f"MIT, {COPYRIGHT}. Paths are the ones the record names, under the work folder `balatro-work/`.", "",
              "## Results these files serve (docs/ledger.csv row, id, section, rule v2 verdict)", ""]
        for n in rows:
            t = by_n[n]
            md.append(f"- row {n} {t['id'] or '(no id)'}: {t['section']}: {t['v2_verdict']}"
                      + (f" ({t['v2_class']})" if t.get("v2_class") else ""))
        md += ["", "## Files", "", "| file | what was done | source sha256 | published sha256 | rows | v2 evidence |",
               "|---|---|---|---|---|---|"]
        for r in recs:
            ev = r["evidence"].replace("|", "/") + ("; moved to balatro-work/archive/ after the measurement" if r["moved"] else "")
            md.append(f"| `{r['path']}` | {r['how']} | `{r['src_sha']}` | `{r['pub_sha']}` | {' '.join(r['rows'])} | "
                      f"{r['pin']}: {ev} |")
        md_b = ("\n".join(md) + "\n").encode()
        members = [(r["path"], r["data"]) for r in recs] + [("MANIFEST.md", md_b), ("LICENSE", LICENSE.encode())]
        sums = "".join(f"{sha256_bytes(d)}  {n}\n" for n, d in members)
        members.append(("SHA256SUMS", sums.encode()))
        p = os.path.join(out, f"{z}.zip")
        write_zip(p, members)
        index.append((f"{z}.zip", sha256_file(p), os.path.getsize(p), len(recs)))
    if antezero:
        index.append(antezero_zip(*antezero, out))
    readme = open(os.path.join(ARCH, "RECORD_README.md"), encoding="utf-8").read()
    table = "\n".join(f"| `{n}` | {k} | {s / 1e6:.1f} MB | `{h}` |" for n, h, s, k in index)
    readme = readme.replace("{{ZIPS}}", "| zip | files | size | sha256 |\n|---|---|---|---|\n" + table)
    sums = "".join(f"{h}  {n}\n" for n, h, _, _ in index)
    rec_members = [("README.md", readme.encode()), ("LICENSE", LICENSE.encode()), ("SHA256SUMS", sums.encode())]
    for f in ("trace.csv", "files.csv", "recompute.csv", "COVERAGE.md", "COVERAGE-v2.md", "COVERAGE-v2.1.md",
              "trace_spec.toml", "trace_spec_v2.toml"):
        rec_members.append((f, open(os.path.join(ARCH, f), "rb").read()))
    write_zip(os.path.join(out, "00-record.zip"), rec_members)
    # beside the zips, for the record's landing page and upload.sh: the README as MANIFEST.md, and SHA256SUMS over
    # every zip and MANIFEST.md
    open(os.path.join(out, "MANIFEST.md"), "wb").write(readme.encode())
    top = sorted(f for f in os.listdir(out) if f.endswith(".zip")) + ["MANIFEST.md"]
    open(os.path.join(out, "SHA256SUMS"), "w").write("".join(f"{sha256_file(os.path.join(out, f))}  {f}\n" for f in top))
    total = sum(s for _, _, s, _ in index) + os.path.getsize(os.path.join(out, "00-record.zip"))
    print(f"built {len(index) + 1} zips, {sum(k for *_, k in index)} files, {total / 1e6:.1f} MB -> {os.path.basename(out)}/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--out")
    ap.add_argument("--scan")
    ap.add_argument("--identifiers", required=True, help="local file, never committed")
    ap.add_argument("--antezero", nargs=2, metavar=("CLONE", "MODEL"), help="the AnteZero clone and its model file")
    a = ap.parse_args()
    ids = read_identifiers(a.identifiers)
    assert ids, "the identifier list is empty"
    out = a.scan or a.out
    if not a.scan:
        build(os.path.expanduser(a.work), os.path.expanduser(a.out), ids,
              [os.path.expanduser(x) for x in a.antezero] if a.antezero else None)
    n, npt, hits = scan(os.path.expanduser(out), ids)
    print(f"identifier check: {n} zip members and {npt} files inside the .pt files scanned (data.pkl and every other "
          f"non-tensor file for identifiers and path traces, tensor storage for identifiers); {len(hits)} hit(s)")
    for h in hits:
        print("HIT", h)
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
