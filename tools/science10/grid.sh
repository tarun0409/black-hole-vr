#!/bin/bash
# SCIENCE-01/10 surveys (run from the repository root): bash tools/science10/grid.sh CPU_DIR
# Profiles from tools/science10_structure.py tables in CPU_DIR/models. Paired against the /09 Gaussian baseline's per-ray files.
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; O=$C/surveys; K=$C/conv; P9=renders/refinements/SCIENCE-01/09/cpu/pairs
mkdir -p $O $K $C/pairs
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science10_survey.py"
R=tools/data/science06/radii.txt; DN=tools/data/science06/dense.txt; KEY=tools/data/science08/key.txt; G="768 1024 0.0125"
vp() { echo "--model $M/$1.dat --vprof $M/$1.vprof --vsplit 1"; }
# controls: the tabulated Gaussian (no split: the /09 arithmetic) and the RMS-matched Gaussian (the /09 analytic path)
$S g10 $R $G --model $M/gauss.dat --vprof $M/gauss.vprof --pair $P9/base --out $O
$S rmsg $R $G --model $M/rmsg.dat --pair $P9/base --out $O
# the grey hydrostatic solution (baseline heating, Newtonian gravity) and one change at a time
$S solved $R $G $(vp solved) --pair $P9/base --save $C/pairs/solved --out $O
$S quad $R $G $(vp quad) --pair $P9/base --out $O
$S rel $R $G $(vp rel) --pair $P9/base --out $O
# labelled MIXED fallback sensitivities (old Gaussian outside the range, smooth transition, two widths) and the low-column rows
$S fb-out150w10 $R $G $(vp fb-out150w10) --pair $P9/base --out $O
$S fb-out150w40 $R $G $(vp fb-out150w40) --pair $P9/base --out $O
$S fb-in10 $R $G $(vp fb-in10) --pair $P9/base --out $O
# 41 states
$S dense-solved $DN $G $(vp solved) --out $O
$S dense-g10 $DN $G --model $M/gauss.dat --vprof $M/gauss.vprof --out $O
echo GRID DONE
# numerics: tools/science10/grid-conv.sh
