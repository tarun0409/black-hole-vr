#!/bin/bash
# SCIENCE-01/11 surveys (run from the repository root): bash tools/science11/grid.sh CPU_DIR
# 21 states, N = 768, aligned blending (atm11 vblend=1), paired against the zero-force control traced the same way (f0b: the /10 table).
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; M10=renders/refinements/SCIENCE-01/10/cpu/models; O=$C/surveys; P=$C/pairs
mkdir -p $O $P
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science11_survey.py"
R=tools/data/science06/radii.txt; DN=tools/data/science06/dense.txt; G="768 1024 0.0125"
vp() { echo "--model $M/$1.dat --vprof $M/$1.vprof --vsplit 1 --vblend 1"; }
$S f0b $R $G --model $M10/solved.dat --vprof $M10/solved.vprof --vsplit 1 --vblend 1 --save $P/f0b --out $O
for n in ${CASES:-f25 f50 f70 f80 skin70-t10 skin70-t3 skm70 f70-in40w20 f70-out40w20 f70-rel}; do
  extra=""; case $n in f70|skm70) extra="--save $P/$n";; esac
  $S $n $R $G $(vp $n) --pair $P/f0b $extra --out $O
done
$S hg70 $R $G --model $M/hg70.dat --pair $P/f0b --save $P/hg70 --out $O
$S dense-f70 $DN $G $(vp f70) --out $O
$S dense-skm70 $DN $G $(vp skm70) --out $O
echo GRID DONE
