"""An agent for the judge's checks (tests/cplus3_judge_check.py J7, J8): plays a fixture's runs move by move, so an attempt with --test-seeds gives
the same game as the fixture. Each run: the fixture's deck and stake, then its moves in order; a run whose moves are used up is abandoned. After
a restart it goes on from the run the judge's menu names (a run cut short keeps the moves it had, so later runs may differ from the fixture's
record, not from its moves).

    python3 tests/script_agent.py <fixture.jsonl>      (lines: {"run", "deck", "stake", "moves"}, as tests/fixtures/judge_art_case.jsonl)
"""
import json
import sys


def main():
    runs = {}
    with open(sys.argv[1]) as f:
        for ln in f:
            if ln.strip():
                r = json.loads(ln)
                runs[r["run"]] = r
    run, k = None, 0

    def send(msg):
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()
    for line in sys.stdin:
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            send({"protocol": 1, "agent": {"name": "script-agent (tests)", "link": "tests/script_agent.py"}})
        elif kind == "menu":
            run, k = runs.get(msg["run"]), 0
            if run is None:
                send({"stop": True})
            else:
                send({"start": {"deck": run["deck"], "stake": run["stake"]}})
        elif kind == "decision":
            if k < len(run["moves"]):
                send({"move": run["moves"][k]})
                k += 1
            else:
                send({"abandon": "the fixture's moves are used up"})
        elif kind == "win":
            send({"endless": False})
        elif kind == "run_end":
            send({"notes": None})
        elif kind in ("done", "error"):
            print(kind, msg, file=sys.stderr, flush=True)
            return


if __name__ == "__main__":
    main()
