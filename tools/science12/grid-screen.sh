#!/bin/bash
# SCIENCE-01/12 screen (run from the repository root): bash tools/science12/grid-screen.sh CPU_DIR
# The opening, R ~ 14, 5, 2, 1.25, 1 r_g and the last frame at N = 384; anchored blending (atm12 vblend=2) unless named.
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; M10=renders/refinements/SCIENCE-01/10/cpu/models; M11=renders/refinements/SCIENCE-01/11/cpu/models; O=$C/screen
mkdir -p $O
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science12_survey.py"
R=tools/science12/screen-radii.txt; G="384 1024 0.0125"
t() { echo "--model $1.dat --vprof $1.vprof --vsplit 1"; }
if [ -z "${ONLY_NEW:-}" ]; then
  for b in 1 2; do
    $S none-C1-b$b $R $G $(t $M10/solved) --vblend $b --out $O
    $S f70-C1-b$b $R $G $(t $M11/f70) --vblend $b --out $O
    $S skin70-C1-b$b $R $G $(t $M11/skin70-t10) --vblend $b --out $O
    $S skm70-C1-b$b $R $G $(t $M11/skm70) --vblend $b --out $O
    $S f70in-C1-b$b $R $G $(t $M11/f70-in40w20) --vblend $b --out $O
  done
fi
for n in ${NAMES:-none-C0.3 f70-C0.3 skin70-C0.3 skinmu-C0.3 none-C0.1 f70-C0.1 skin70-C0.1 skinmu-C0.1 none-C0.04 f70-C0.04 skin70-C0.04 skinmu-C0.04 f70-Cin0.1}; do
  [ -f $M/$n.vprof ] && $S $n $R $G $(t $M/$n) --vblend 2 --out $O
done
echo SCREEN DONE
