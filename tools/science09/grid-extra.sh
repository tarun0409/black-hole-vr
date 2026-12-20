#!/bin/bash
# SCIENCE-01/09 supplementary runs: the zero-width limit of the outer taper at the exterior states, and the 41-state playback check.
#   bash tools/science09/grid-extra.sh OUT_DIR
set -euo pipefail
O=${1:?out dir}
M=$O/../models; P=$O/../pairs
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
PY=".venv/Scripts/python -X utf8"
S="$PY tools/science09_survey.py"; T="$PY tools/science09_edges.py taper"
X=tools/data/science09/outer.txt; D=tools/data/science06/dense.txt; G="768 1024 0.0125"
for w in 0.25 0.05; do [ -f $M/to$w.dat ] || $T $M/to$w.dat 0 $w; done
for w in 0.25 0.05 1 5 20; do $S x-to$w $X $G --model $M/to$w.dat --out $O; done
$S x-base $X $G --out $O
$S dense-base $D $G --out $O
for c in ti1 to1 to20 tio1-20; do $S dense-$c $D $G --model $M/$c.dat --out $O; done
echo EXTRA DONE
