#!/usr/bin/env bash
# Full replays of c07 and c08 side by side (reads only): replay_full.sh [fast|full], default fast. Not resumable: a stopped one starts over.
cd ~/balatro-work/cplus3-proof && . ~/balatro/venv/bin/activate || exit 1
h=${1:-fast}; exec 9> lock; flock -n 9 || { echo "already running"; exit 3; }
trap 'trap "" INT TERM; kill 0; wait; echo stopped' INT TERM HUP
for c in c07 c08; do python3 -u replay_full.py $c $h $2 9>&- & done 2>&1 | tee replay_$h.log
echo "DONE: tell Claude"
