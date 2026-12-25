"""The agent's sandbox (docs/cplus3-judge.md, "The sandbox"; docs/hypotheses-cplusplus.md, 2026-12-25, the cplus3-judge task).

The judge starts the agent through this. Docker, bubblewrap and sudo aren't on chud's WSL; unprivileged user namespaces are, so the sandbox is
built from them with util-linux (unshare, pivot_root, setpriv):

- a new user namespace (the agent is root there and nobody outside), a new network namespace (only a loopback that is down: no network), a new
  PID namespace with its own /proc (the judge and every other process are invisible), a new mount namespace;
- a new root on a private tmpfs holding only, read-only: /usr (the system's programs and libraries; /bin, /lib, /lib64 and /sbin link into it),
  the few files of /etc the loader needs, the Python environment, the agent's own folder and the files its command names (its weights);
  /tmp and /dev/shm are private tmpfs, /dev has null, zero, random and urandom only;
- pivot_root into it and the old root unmounted, so no path leads back to the machine's files (a chroot alone can be escaped by root);
- every capability dropped (bounding set, inheritable, ambient) and no_new_privs set before the agent runs, so it can't mount, remount the
  read-only folders writable, or unshare again;
- a clean environment: PATH, HOME=/tmp, LANG, one thread for the maths libraries. Nothing of the judge's.

Its only channel is stdin and stdout, which the judge holds (stderr goes to the judge's agent.log). What it leaves open is in docs/cplus3-judge.md.

    python3 tools/sandbox.py [--ro PATH]... [--cwd DIR] -- <command...>       (what the judge runs; --check prints what it can use)
"""
import argparse
import os
import shutil
import subprocess
import sys

ETC = ("ld.so.cache", "localtime", "nsswitch.conf")
DEVICES = ("null", "zero", "random", "urandom")
ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "LANG": "C.UTF-8", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
       "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1"}
NEED = ("unshare", "pivot_root", "setpriv", "mount", "umount")


def available():
    """What this machine offers for a sandbox: {"docker", "bwrap", "userns"} -> bool. The judge uses user namespaces (see the docstring)."""
    out = {"docker": bool(shutil.which("docker")), "bwrap": bool(shutil.which("bwrap"))}
    out["userns"] = all(shutil.which(t) for t in NEED) and subprocess.run(
        ["unshare", "-Urnmpf", "--mount-proc", "true"], capture_output=True).returncode == 0
    return out


def command(argv, ro=(), cwd=None):
    """The argv that runs `argv` in the sandbox, with these paths visible read-only at the same place (the Python environment is added)."""
    paths = [sys.prefix, *ro]
    seen = []
    for p in paths:
        p = os.path.abspath(p)      # visible where the command names it; bound from where it really is
        if p not in seen:
            seen.append(p)
    inner = [sys.executable, "-I", os.path.abspath(__file__), "--inside", "--cwd", os.path.realpath(cwd or os.getcwd()), "--venv", sys.prefix]
    for p in seen:
        inner += ["--ro", p]
    return ["unshare", "--user", "--map-root-user", "--net", "--mount", "--pid", "--fork", "--kill-child", *inner, "--", *argv]


def sh(*args):
    subprocess.run(args, check=True)


def bind(src, dst, ro=True):
    if os.path.isdir(src):
        os.makedirs(dst, exist_ok=True)
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "a").close()
    sh("mount", "--rbind" if os.path.isdir(src) else "--bind", src, dst)
    if ro:
        sh("mount", "-o", "remount,bind,ro", dst)


def inside(ro, cwd, argv, venv):
    """Runs in the new namespaces as their root: builds the new root, pivots into it, drops every capability and runs argv."""
    root = "/tmp/.cplus3-sandbox-root"
    os.makedirs(root, exist_ok=True)
    sh("mount", "--make-rprivate", "/")
    sh("mount", "-t", "tmpfs", "-o", "mode=755", "sandbox", root)
    bind("/usr", root + "/usr")
    for link in ("bin", "lib", "lib64", "sbin"):
        if os.path.islink("/" + link):
            os.symlink(os.readlink("/" + link), f"{root}/{link}")
    for f in ETC:
        if os.path.exists("/etc/" + f):
            bind(os.path.realpath("/etc/" + f), f"{root}/etc/{f}")
    for d in DEVICES:
        bind("/dev/" + d, f"{root}/dev/{d}", ro=False)
    for d in ("tmp", "dev/shm"):
        os.makedirs(f"{root}/{d}", exist_ok=True)
        sh("mount", "-t", "tmpfs", "-o", "mode=1777", "sandbox", f"{root}/{d}")
    done = ["/usr"]
    for p in ro:
        if any(p == d or p.startswith(d + "/") for d in done):
            continue            # already visible through a folder bound above
        bind(os.path.realpath(p), root + p)
        done.append(p)
    os.makedirs(root + "/proc", exist_ok=True)
    sh("mount", "-t", "proc", "proc", root + "/proc")
    os.makedirs(root + "/.old", exist_ok=True)
    os.chdir(root)
    sh("pivot_root", ".", ".old")
    os.chdir("/")
    sh("umount", "-l", "/.old")
    os.rmdir("/.old")
    sh("mount", "-o", "remount,ro,bind", "/")
    os.chdir(cwd if os.path.isdir(cwd) else "/tmp")
    os.execve("/usr/bin/setpriv", ["setpriv", "--no-new-privs", "--inh-caps=-all", "--ambient-caps=-all", "--bounding-set=-all", "--", *argv],
              dict(ENV, PATH=f"{venv}/bin:{ENV['PATH']}", VIRTUAL_ENV=venv))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--check", action="store_true", help="print what this machine offers and stop")
    ap.add_argument("--ro", action="append", default=[])
    ap.add_argument("--cwd", default=os.getcwd())
    ap.add_argument("--venv", default=sys.prefix, help=argparse.SUPPRESS)
    ap.add_argument("argv", nargs="*")
    a = ap.parse_args()
    if a.check:
        print(available())
        return
    if a.inside:
        inside(a.ro, a.cwd, a.argv, a.venv)
    os.execvp("unshare", command(a.argv, a.ro, a.cwd))


if __name__ == "__main__":
    main()
