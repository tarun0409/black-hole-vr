#!/bin/bash
# SCIENCE-01/12 surveys (run from the repository root): bash tools/science12/grid.sh CPU_DIR
# 21 states, N = 768, atm12 anchored blending (vblend=2). C = 1 cases paired with the /11 runs (vblend=1) on identical rays; reduced-column
# cases paired with their C = 1 partner.
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; M10=renders/refinements/SCIENCE-01/10/cpu/models; M11=renders/refinements/SCIENCE-01/11/cpu/models
P11=renders/refinements/SCIENCE-01/11/cpu/pairs; O=$C/surveys; P=$C/pairs
mkdir -p $O $P
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science12_survey.py"
R=tools/data/science06/radii.txt; DN=tools/data/science06/dense.txt; G="768 1024 0.0125"
t() { echo "--model $1.dat --vprof $1.vprof --vsplit 1 --vblend 2"; }
# numerical correction at C = 1 (against /11 on common rays)
$S none-C1 $R $G $(t $M10/solved) --pair $P11/f0b --save $P/none-C1 --out $O
$S f70-C1 $R $G $(t $M11/f70) --pair $P11/f70 --save $P/f70-C1 --out $O
$S skm70-C1 $R $G $(t $M11/skm70) --pair $P11/skm70 --out $O
$S skin70-C1 $R $G $(t $M11/skin70-t10) --pair $P/none-C1 --save $P/skin70-C1 --out $O
$S f70in-C1 $R $G $(t $M11/f70-in40w20) --pair $P/f70-C1 --out $O
# column: reduced-column partners
for c in ${CS:-0.1 0.04}; do
  $S none-C$c $R $G $(t $M/none-C$c) --pair $P/none-C1 --out $O
  $S f70-C$c $R $G $(t $M/f70-C$c) --pair $P/f70-C1 --save $P/f70-C$c --out $O
  $S skin70-C$c $R $G $(t $M/skin70-C$c) --pair $P/skin70-C1 --save $P/skin70-C$c --out $O
done
$S f70-Cin0.1 $R $G $(t $M/f70-Cin0.1) --pair $P/f70-C1 --out $O
$S skinmu-C0.1 $R $G $(t $M/skinmu-C0.1) --pair $P/skin70-C1 --out $O
# 41 states for the reduced-column pair
$S dense-f70-C0.1 $DN $G $(t $M/f70-C0.1) --out $O
$S dense-skin70-C0.1 $DN $G $(t $M/skin70-C0.1) --out $O
echo GRID DONE
