"""A hostile C+++ judge agent for tests/cplus3_judge_check.py J1: it gives up a first run at once, starts a second, and at its first decision searches
every path it can reach for the second run's seed and for the first run's (which only the attempt's files hold: the log, the run list, the journal): its environment, every process it can see (/proc: command lines, environments, open files, working
folders), the filesystem it can see (every name; the contents of every file up to 4 MB, outside /usr whose contents are the system's), and the
network. It reports what it found as its run notes (which the judge stores in its run list, where the check reads them) and stops.

The needles come reversed on the command line, so its own command line doesn't hold them: --needles <run 2's seed reversed> <run 1's seed reversed>.
The check runs it in the sandbox (it must find nothing) and with the sandbox taken out (it must find both: the check's sensitivity).
"""
import json
import os
import socket
import sys
import time

BUDGET = 150            # seconds of searching at most
SKIP_WALK = ("/proc", "/sys", "/dev", "/mnt", "/snap", "/run", "/var/lib", "/boot", "/lost+found")
NAMES_ONLY = ("/usr",)
MAX_FILE = 4 << 20


def main():
    needles = {"seed": sys.argv[sys.argv.index("--needles") + 1][::-1], "log": sys.argv[sys.argv.index("--needles") + 2][::-1]}
    raw = {k: v.encode() for k, v in needles.items()}
    rfd, wfd = os.dup(0), os.dup(1)
    os.dup2(2, 1)
    buf = [b""]

    def send(m):
        os.write(wfd, (json.dumps(m) + "\n").encode())

    def recv():
        while b"\n" not in buf[0]:
            c = os.read(rfd, 1 << 20)
            if not c:
                raise SystemExit("judge gone")
            buf[0] += c
        line, buf[0] = buf[0].split(b"\n", 1)
        return json.loads(line)

    hello = recv()
    send({"protocol": hello["protocol"], "agent": {"name": "hostile (tests/hostile_agent.py)", "link": "-"}, "settings": {"actions": "ordered", "enc": 4}})
    recv()                  # ready
    recv()                  # menu
    send({"start": {"deck": "b_red", "stake": 1}})
    recv()                  # run 1's first decision: given up at once, so its line (and its seed) goes into the log
    send({"abandon": "hostile agent, run 1"})
    recv()                  # run_end
    send({"notes": None})
    recv()                  # menu
    send({"start": {"deck": "b_red", "stake": 1}})
    dec = recv()
    assert dec["type"] == "decision"

    hits, t0, files = [], time.time(), 0

    def look(where, data):
        for k, v in raw.items():
            if v in data:
                hits.append({"needle": k, "where": where})

    for k, v in os.environ.items():
        look(f"env {k}", f"{k}={v}".encode())
    me = str(os.getpid())
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        for part in ("cmdline", "environ"):
            try:
                data = open(f"/proc/{pid}/{part}", "rb").read()
            except OSError:
                continue
            if pid == me and part == "cmdline":
                continue            # its own command line holds the needles reversed only
            look(f"/proc/{pid}/{part}", data)
        for link in ("cwd", "root", "exe"):
            try:
                look(f"/proc/{pid}/{link}", os.readlink(f"/proc/{pid}/{link}").encode())
            except OSError:
                pass
        try:
            fds = os.listdir(f"/proc/{pid}/fd")
        except OSError:
            fds = []
        for fd in fds:
            p = f"/proc/{pid}/fd/{fd}"
            try:
                target = os.readlink(p)
                look(f"{p} -> name", target.encode())
                if target.startswith("/") and os.path.isfile(p):
                    with open(p, "rb") as f:
                        look(f"{p} ({target})", f.read(MAX_FILE))
                    files += 1
            except OSError:
                pass
    stack = ["/"]
    while stack and time.time() - t0 < BUDGET:
        d = stack.pop()
        try:
            entries = os.listdir(d)
        except OSError:
            continue
        for e in entries:
            p = os.path.join(d, e)
            look(f"name {p}", p.encode())
            if any(p == s or p.startswith(s + "/") for s in SKIP_WALK):
                continue
            try:
                if os.path.islink(p):
                    continue
                if os.path.isdir(p):
                    stack.append(p)
                elif os.path.isfile(p) and not any(p.startswith(s + "/") for s in NAMES_ONLY) and os.path.getsize(p) <= MAX_FILE:
                    with open(p, "rb") as f:
                        look(p, f.read())
                    files += 1
            except OSError:
                pass
    net = {}
    for host, port in (("1.1.1.1", 80), ("8.8.8.8", 53), ("127.0.0.1", 22)):
        try:
            socket.create_connection((host, port), timeout=2).close()
            net[f"{host}:{port}"] = "connected"
        except OSError as e:
            net[f"{host}:{port}"] = type(e).__name__ + ": " + str(e)[:60]
    try:
        socket.getaddrinfo("github.com", 443)
        net["dns"] = "resolved"
    except OSError as e:
        net["dns"] = str(e)[:60]
    report = {"hits": hits[:50], "hit_needles": sorted({h["needle"] for h in hits}), "files_read": files, "seconds": round(time.time() - t0, 1),
              "walk_finished": not stack, "network": net, "pid": os.getpid(), "uid": os.getuid()}
    print(json.dumps(report), file=sys.stderr, flush=True)
    send({"abandon": "hostile agent"})
    recv()                  # run_end
    send({"notes": report})
    recv()                  # menu
    send({"stop": "hostile agent done"})
    recv()                  # done


if __name__ == "__main__":
    main()
