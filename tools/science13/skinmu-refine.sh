#!/bin/bash
# SCIENCE-01/13: the targeted refinement of the /12 fractional-column case skinmu-C0.1 the /12 review asked for (run from the repository root):
# bash tools/science13/skinmu-refine.sh OUT_DIR.  Key states (incl. 1.25 r_g and the last frame) under N = 1536, orbit 2048 per pi and the
# finer transfer step and split; and 41 states at the base setting.
set -euo pipefail
O=${1:?out dir}; mkdir -p $O
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science12_survey.py"
M=renders/refinements/SCIENCE-01/12/cpu/models/skinmu-C0.1
A="--model $M.dat --vprof $M.vprof --vsplit 1 --vblend 2"
KEY=tools/data/science08/key.txt; DN=tools/data/science06/dense.txt
$S skinmu-C0.1@orb $KEY 768 2048 0.0125 $A --out $O
$S skinmu-C0.1@split $KEY 768 1024 0.003125 $A --vdl 0.1 --vdx 0.05 --vmaxd 16 --out $O
$S skinmu-C0.1@n1536 $KEY 1536 1024 0.0125 $A --out $O
$S dense-skinmu-C0.1 $DN 768 1024 0.0125 $A --out $O
echo REFINE DONE
