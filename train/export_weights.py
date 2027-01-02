"""Exports a training checkpoint as a small, model-only weights file for release.

Keeps the network weights, each tensor exactly as the checkpoint holds it (every checkpoint so far is float32),
and what is needed to use them and to know what they are: vocabulary, architecture, action set and encoding, the
reward it was trained on, the repo commit and Balatro.exe hash it was trained against, its round and evaluation.
Drops the optimizer, retry pools and other training state. Contains no game code.

A bare state dict (the imitation runs' `imitate.pt`) has no vocabulary, architecture or provenance of its own:
`--meta-from` names the checkpoint of the same run to take them from, and the file's note says so.

usage: python3 export_weights.py CHECKPOINT OUT.pt --version 0.3-beta [--note "..."] [--meta-from CKPT]
                                 [--identifiers FILE]
Load with torch.load(path, weights_only=True); see play.py.
"""
import argparse
import datetime
import hashlib
import json
import os
import re

import torch


PATH_KEYS = {"src", "out", "resume", "mirror_dir", "spill_dir", "bc", "sil_seed", "mods", "inject",
             "imitate", "agreement_from"}
# Paths to a released weights file or a checkpoint: kept as the file's name, which says what it was.
NAME_KEYS = {"moe_init", "moe_early", "init_weights"}
# Paths into another run's folder (v6): kept as <run>/<file>, e.g. v6dt/best.pt.
RUN_FILE_KEYS = {"warm_start", "agreement_set"}
# Any other absolute local path left in a string (a key the lists above don't name, in an older run's settings):
# kept as its last part, as NAME_KEYS are. Linux home and mounted drives, Windows drives and WSL shares.
LOCAL_PATH = re.compile(r"(?:(?<![\w/])(?:/home|/mnt|/root|/Users)/|(?<![A-Za-z])[A-Za-z]:(?:\\\\|\\|/)(?!/)|\\\\\\\\wsl|\\\\wsl)[^\s\"',;]*")
# The same pattern as tools/build_archive.py's LOCAL_PATH (build_archive asserts they match). The lookarounds keep a
# URL ("https://...") and a word ending in a letter and colon from reading as a Windows drive.
# Written in two parts so this file passes the repo's identifier check, whose list holds the same prefixes.
LEAKS = ("LAPTOP", "/ho" + "me/", "/m" + "nt/", "C:\\", "Users")


def scrub_string(s):
    """s with every absolute local path replaced by its last part."""
    return LOCAL_PATH.sub(lambda m: os.path.basename(m.group(0).replace("\\", "/").rstrip("/")) or "<local path>", s)


def _scrub(v):
    if isinstance(v, str):
        return scrub_string(v)
    if isinstance(v, list):
        return [_scrub(x) for x in v]
    if isinstance(v, dict):
        return {k: _scrub(x) for k, x in v.items()}
    return v


def public_provenance(prov):
    """Provenance without anything that identifies the machine or its owner: no host name, and
    local paths replaced by a placeholder. Training settings, commit and game hash stay."""
    prov = json.loads(json.dumps(prov, default=str))
    prov.pop("host", None)
    cfg = prov.get("config", {})
    for k in list(cfg):
        v = cfg[k]
        if k in PATH_KEYS and v:
            cfg[k] = [os.path.basename(str(x).rstrip("/")) for x in v] if isinstance(v, list) else "<local path>"
        elif k in NAME_KEYS and v:
            cfg[k] = [os.path.basename(str(x)) for x in v] if isinstance(v, list) else os.path.basename(str(v))
        elif k in RUN_FILE_KEYS and v:
            cfg[k] = "/".join(str(v).replace("\\", "/").rstrip("/").split("/")[-2:])
    return _scrub(prov)


def read_identifiers(path):
    """The identifier list: one string per line (user names, host names, path prefixes), '#' comments.
    Kept in a local file that is never committed."""
    if not path:
        return []
    return [ln.strip() for ln in open(path, encoding="utf-8") if ln.strip() and not ln.lstrip().startswith("#")]


def find_identifiers(text, identifiers):
    """The identifiers (case ignored) that occur in text."""
    low = text.lower()
    return [i for i in identifiers if i.lower() in low]


def build(ck, version, note="", meta=None, meta_name=None):
    """The release dict for checkpoint ck. A bare state dict takes vocabulary, architecture and provenance
    from meta (a checkpoint of the same run)."""
    if isinstance(ck.get("model"), dict):
        sd, src = ck["model"], ck
    else:
        assert meta is not None, "a bare state dict needs --meta-from (a checkpoint of the same run)"
        assert all(torch.is_tensor(v) for v in ck.values()), "not a checkpoint and not a state dict"
        sd, src = ck, meta
        extra = f"bare state dict; vocabulary, architecture and provenance from {meta_name or 'a checkpoint of its run'}"
        note = f"{note}; {extra}" if note else extra
    prov = src.get("provenance", {})
    arch = dict(src.get("arch", {}))
    arch.setdefault("enc", 1)
    arch.setdefault("actions", "subsets")
    bare = src is not ck
    return {
        "format": "balatro-headless-weights/1",
        "model_version": version,
        "exported_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": note,
        "state_dict": {k: v.detach().cpu().clone().contiguous() for k, v in sd.items()},
        "vocab": list(src["vocab"]),
        "arch": arch,
        "trained": {
            "iteration": None if bare else ck.get("iteration"),
            "best_eval_blinds": None if bare else ck.get("best_eval"),
            "games": None if bare else ck.get("games_total", ck.get("games")),
            "reward": prov.get("reward", src.get("reward")),
            "provenance": public_provenance(prov),
        },
    }


def check_metadata(out, identifiers=()):
    """Asserts that the metadata (everything but the tensors) holds no local path, host or listed identifier."""
    meta = json.dumps({k: v for k, v in out.items() if k != "state_dict"}, default=str)
    for leak in LEAKS:
        assert leak not in meta, f"exported metadata still contains '{leak}'"
    found = find_identifiers(meta + " " + " ".join(out["state_dict"]), identifiers)
    assert not found, f"exported metadata contains {len(found)} listed identifier(s)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt")
    ap.add_argument("out")
    ap.add_argument("--version", required=True, help="model version, e.g. 0.3-beta")
    ap.add_argument("--note", default="")
    ap.add_argument("--meta-from", help="for a bare state dict: a checkpoint of the same run")
    ap.add_argument("--identifiers", help="local file listing identifiers that must not appear (never committed)")
    a = ap.parse_args()
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    meta = torch.load(a.meta_from, map_location="cpu", weights_only=False) if a.meta_from else None
    out = build(ck, a.version, a.note, meta, os.path.basename(a.meta_from) if a.meta_from else None)
    check_metadata(out, read_identifiers(a.identifiers))
    torch.save(out, a.out)
    h = hashlib.sha256(open(a.out, "rb").read()).hexdigest()
    n = sum(v.numel() for v in out["state_dict"].values())
    print(json.dumps({"out": os.path.basename(a.out), "sha256": h, "params": n, "arch": out["arch"],
                      "iteration": out["trained"]["iteration"],
                      "best_eval_blinds": out["trained"]["best_eval_blinds"]}, indent=1))


if __name__ == "__main__":
    main()
