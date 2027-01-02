#!/bin/bash
# Run95 ready to run (docs/hypotheses-reweight.md, design 1 and 2). Resumes: each step is skipped when its result is already there.
#
# AnteZero is not ours: namecallfilter/antezero (https://github.com/namecallfilter/antezero, MIT), branch run95-gcp, pinned at
# 31184da5315839aef26db86d3e49b90393e4899d. This script clones it beside this repository (~/balatro/antezero-run95; the clone at 4fe07f7,
# ~/balatro/antezero, is left alone), reassembles Run95's checkpoint outside the repository, and installs into the venv, in its own folder
# <venv>/az-run95 (the judge's sandbox shows the agent the venv, read only):
#   site/antezero_sim   AnteZero's Python bindings at 31184da, built from the clone (maturin; the venv's own antezero_sim, 4fe07f7's, stays)
#   site/run95_bridge   ours: reproduce/antezero/run95_bridge, a pyo3 crate over the clone's `sim` crate
#   agent/src, agent/data   the clone's agent/src (antezero_agent: Run95's Policy) and agent/data/ids.json, copied unchanged
# The two crates build with LTO off and 16 codegen units instead of AnteZero's fat LTO (the same code and floating point, built faster).
#
#   bash reproduce/antezero/run95_setup.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
AZ=$(cd "$REPO/.." && pwd)/antezero-run95
COMMIT=31184da5315839aef26db86d3e49b90393e4899d
WORK=${BALATRO_WORK:-$HOME/balatro-work}
source "$HOME/balatro/venv/bin/activate"
DEST="$VIRTUAL_ENV/az-run95"

if [ ! -d "$AZ" ]; then
  git clone -q --no-checkout https://github.com/namecallfilter/antezero "$AZ"
  git -C "$AZ" fetch -q origin run95-gcp
  git -C "$AZ" checkout -q "$COMMIT"
fi
[ "$(git -C "$AZ" rev-parse HEAD)" = "$COMMIT" ] || { echo "$AZ is not at $COMMIT"; exit 1; }
[ -z "$(git -C "$AZ" status --porcelain --untracked-files=no)" ] || { echo "$AZ has changes to AnteZero's files"; exit 1; }

python3 "$HERE/run95_ready.py" --az "$AZ" --out "$WORK/antezero/run95/last.pt"

export CARGO_PROFILE_RELEASE_LTO=false CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
mkdir -p "$DEST/site" "$DEST/wheels"
if [ ! -d "$DEST/site/antezero_sim" ] || [ "$(cat "$DEST/antezero_sim.commit" 2>/dev/null)" != "$COMMIT" ]; then
  (cd "$AZ/sim/py" && CARGO_TARGET_DIR="$AZ/target" maturin build --release -q -o "$DEST/wheels/az")
  pip install -q --no-deps --upgrade --target "$DEST/site" "$DEST"/wheels/az/antezero_sim-*.whl
  echo "$COMMIT" > "$DEST/antezero_sim.commit"
fi
(cd "$HERE/run95_bridge" && CARGO_TARGET_DIR="$AZ/target-bridge" maturin build --release -q -o "$DEST/wheels/bridge")
pip install -q --no-deps --upgrade --target "$DEST/site" "$(ls -t "$DEST"/wheels/bridge/run95_bridge-*.whl | head -1)"
rm -rf "$DEST/agent"
mkdir -p "$DEST/agent/data"
cp -r "$AZ/agent/src" "$DEST/agent/src"
cp "$AZ/agent/data/ids.json" "$DEST/agent/data/"
mkdir -p "$DEST/mod" && cp "$AZ/mod/src/state.lua" "$DEST/mod/"
echo "$COMMIT" > "$DEST/agent/COMMIT"
PYTHONPATH="$DEST/site:$DEST/agent/src" python3 -c "import antezero_sim, run95_bridge; from antezero_agent.models.rl_policy import Policy; print('run95 ready:', run95_bridge.sizes(), run95_bridge.ANTEZERO_COMMIT)"
