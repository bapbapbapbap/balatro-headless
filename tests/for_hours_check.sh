#!/usr/bin/env bash
# tools/for_hours.sh: its hours, its exit codes, its lock, and that a stop leaves nothing running. Usage: bash tests/for_hours_check.sh
f=$(cd "$(dirname "$0")/.." && pwd)/tools/for_hours.sh; d=$(mktemp -d); fails=0
check() { if [ "$2" = 1 ]; then echo "ok   $1"; else echo "FAIL $1"; fails=1; fi; }
child='sleep 61.7 & sleep 61.7 & wait'                       # a command with children of its own
left() { pgrep -fc 'sleep 61[.]7'; }
bash $f 1 $d/a true;           check "a command that ends: exit 0" $([ $? = 0 ] && echo 1)
bash $f 1 $d/a bash -c 'exit 7'; check "a command that fails: its own exit code" $([ $? = 7 ] && echo 1)
bash $f 0.0003 $d/a bash -c "$child" > $d/out; c=$?; sleep 0.5
check "its hours are up: exit 0, and its children are stopped" $([ $c = 0 ] && [ "$(left)" = 0 ] && grep -q "hours are up" $d/out && echo 1)
for s in INT TERM HUP; do
  # python starts it with the signals at their defaults; a shell's background job would ignore INT
  python3 - $f $d/b $s "$child" <<'P'
import signal, subprocess, sys, time
f, lock, name, child = sys.argv[1:5]
p = subprocess.Popen(["bash", f, "1", lock, "bash", "-c", child], stdout=subprocess.DEVNULL)
time.sleep(0.7)
second = subprocess.run(["bash", f, "1", lock, "true"], stdout=subprocess.DEVNULL).returncode
p.send_signal(getattr(signal, "SIG" + name))
raise SystemExit(0 if second == 3 and p.wait(10) == 130 else 1)
P
  c=$?; sleep 0.3
  check "SIG$s: a second start is refused while it runs; then everything is stopped" $([ $c = 0 ] && [ "$(left)" = 0 ] && echo 1)
done
bash $f 1 $d/b true;           check "after a stop it starts again" $([ $? = 0 ] && echo 1)
rm -rf "$d"; [ $fails = 0 ] && echo "ALL PASS" || { echo FAILED; exit 1; }
