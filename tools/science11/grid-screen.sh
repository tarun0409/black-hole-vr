#!/bin/bash
# SCIENCE-01/11 screen (run from the repository root): bash tools/science11/grid-screen.sh CPU_DIR
# Every candidate table at the key states, N = 384, aligned blending; only informative cases go on to the full surveys (grid.sh).
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; M10=renders/refinements/SCIENCE-01/10/cpu/models; O=$C/screen
mkdir -p $O
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science11_survey.py"
KEY=tools/data/science08/key.txt; G="384 1024 0.0125"
[ -n "${SKIP0:-}" ] || $S f0 $KEY $G --model $M10/solved.dat --vprof $M10/solved.vprof --vsplit 1 --vblend 1 --out $O
[ -n "${SKIP0:-}" ] || $S f0-blend0 $KEY $G --model $M10/solved.dat --vprof $M10/solved.vprof --vsplit 1 --out $O
for n in ${NAMES:-f0r f25 f50 f70 f80 skin70-t3 skin70-t10 skin70-t100 skm70 f70-in40w20 f70-out40w20 f70-rel}; do
  $S $n $KEY $G --model $M/$n.dat --vprof $M/$n.vprof --vsplit 1 --vblend 1 --out $O
done
[ -n "${SKIPG:-}" ] || $S hg70 $KEY $G --model $M/hg70.dat --out $O
[ -n "${SKIPG:-}" ] || $S g09 $KEY $G --model tools/data/science06/model.dat --out $O
echo SCREEN DONE
