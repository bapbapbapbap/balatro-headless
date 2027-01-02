"""Run95 ready to load: reassembles AnteZero's Run95 checkpoint from the pinned clone and checks its sha256 (docs/hypotheses-reweight.md, design 1).

**AnteZero is not ours.** namecallfilter's (https://github.com/namecallfilter/antezero, MIT), branch run95-gcp, pinned at
31184da5315839aef26db86d3e49b90393e4899d. None of its code or weights are in this repository: this script reads the clone's
checkpoints/az_run95_d384_l8_u11900/last.pt.xz.part* and writes last.pt outside the repository, as the checkpoint's README says
(`cat last.pt.xz.part* | xz -d > last.pt`).

**Ours** (Claude's, reviewed by chud): this file.

    python3 reproduce/antezero/run95_ready.py --az ~/balatro/antezero-run95 --out ~/balatro-work/antezero/run95/last.pt
    python3 reproduce/antezero/run95_ready.py --check ~/balatro-work/antezero/run95/last.pt      # exit 1 unless the sha256 is Run95's
"""
import argparse
import glob
import hashlib
import lzma
import os
import subprocess
import sys

COMMIT = "31184da5315839aef26db86d3e49b90393e4899d"
SHA256 = "06e896f762abe94dcbf8bad85b7185d5c6fdf93925c8b97548a7b44f7dd269a8"
PARTS = "checkpoints/az_run95_d384_l8_u11900/last.pt.xz.part*"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check(path):
    got = sha256(path)
    ok = got == SHA256
    print(f"{path}: sha256 {got} {'= Run95 (AnteZero 31184da)' if ok else '!= ' + SHA256}")
    return ok


def assemble(az, out):
    head = subprocess.run(["git", "-C", az, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if head != COMMIT:
        raise SystemExit(f"{az} is at {head or '?'}, not {COMMIT}")
    parts = sorted(glob.glob(os.path.join(az, PARTS)))
    if not parts:
        raise SystemExit(f"no {PARTS} in {az}")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = out + ".tmp"
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    with open(tmp, "wb") as w:
        for p in parts:
            with open(p, "rb") as r:
                for block in iter(lambda: r.read(1 << 20), b""):
                    w.write(dec.decompress(block))
    if not dec.eof:
        raise SystemExit("the xz stream ended early")
    os.replace(tmp, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--az", help="the clone at 31184da")
    ap.add_argument("--out", help="where last.pt goes")
    ap.add_argument("--check", help="only check this file's sha256")
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if check(a.check) else 1)
    if not (a.az and a.out):
        ap.error("--az and --out, or --check")
    if not (os.path.exists(a.out) and check(a.out)):
        assemble(a.az, a.out)
        sys.exit(0 if check(a.out) else 1)


if __name__ == "__main__":
    main()
