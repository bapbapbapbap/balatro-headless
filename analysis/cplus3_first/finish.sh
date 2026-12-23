#!/usr/bin/env bash
# 12 copies of cpp3-006 side by side for $1 hours (default 8). Ctrl+C stops all; run it again to go on. Log: finish/finish.log
cd ~/balatro-work/cplus3-machine && . ~/balatro/venv/bin/activate || exit 1
mkdir -p finish; exec 9> finish/lock; flock -n 9 || { echo "already running"; exit 3; }
trap 'trap "" INT TERM; kill 0; wait; echo stopped' INT TERM HUP
for k in 01 02 03 04 05 06 07 08 09 10 11 12; do python3 -u finish_copy.py c$k ${1:-8} 9>&- & done 2>&1 | tee -a finish/finish.log
echo "DONE: tell Claude"
