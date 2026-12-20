#!/bin/bash
# SCIENCE-01/09 inner sharp-displacement controls with the black outer-wall rule mirrored at the displaced inner edge (iwall=1).
# Without it a sharp inner edge at tau0 >> 1 exposes the deep Milne source sideways (grid.sh di*). Run from the repository root:
# bash tools/science09/grid-iwall.sh OUT_DIR (the cpu/ folder holding pairs/)
set -euo pipefail
O=${1:?out dir}; P=$O/../pairs
mkdir -p $O
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science09_survey.py"
R=tools/data/science06/radii.txt; G="768 1024 0.0125"
$S iw-base   $R $G --iwall 1 --pair $P/base --out $O
$S iw-di0.05 $R $G --rin 6.0272 --iwall 1 --pair $P/base --out $O
$S iw-di0.25 $R $G --rin 6.1335 --iwall 1 --pair $P/base --out $O
$S iw-di1    $R $G --rin 6.4971 --iwall 1 --pair $P/base --out $O
echo IWALL DONE
