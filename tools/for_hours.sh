#!/usr/bin/env bash
# Runs a command for at most so many hours, alone: for_hours.sh <hours> <lock file> <command> ...
#   exit 0: it finished, or its hours were up (it and everything it started are then stopped); else its own exit code.
#   Ctrl+C, or closing the window, stops everything it started too. While anything it started still runs, a second one with the
#   same lock file refuses to start, so two never write the same saves. (tests/for_hours_check.sh)
hours=$1 lock=$2; shift 2
exec 9> "$lock" || exit 1
flock -n 9 || { echo "for_hours: something started with $lock is still running; nothing was started"; exit 3; }
timeout -k 30 "${hours}h" "$@" < /dev/null &       # timeout puts the command in a group of its own and passes a TERM on to all of it
p=$!
trap 'trap "" INT TERM HUP; kill -TERM $p 2>/dev/null; wait $p; echo "for_hours: stopped by hand"; exit 130' INT TERM HUP
wait $p; code=$?
[ $code = 124 ] && { echo "for_hours: $hours hours are up; stopped"; exit 0; }
exit $code
