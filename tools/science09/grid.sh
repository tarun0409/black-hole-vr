#!/bin/bash
# SCIENCE-01/09 edge-intervention grid (21 film states, paired to the baseline at the key states). Run from the repository root:
#   bash tools/science09/grid.sh OUT_DIR
set -euo pipefail
O=${1:?out dir}
M=$O/../models; P=$O/../pairs
mkdir -p $O $M $P
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
PY=".venv/Scripts/python -X utf8"
S="$PY tools/science09_survey.py"; T="$PY tools/science09_edges.py taper"
R=tools/data/science06/radii.txt; G="768 1024 0.0125"
for w in 0.05 0.25 1; do [ -f $M/ti$w.dat ] || $T $M/ti$w.dat $w 0; done
for w in 1 5 20; do [ -f $M/to$w.dat ] || $T $M/to$w.dat 0 $w; done
for c in "0.05 1" "0.25 5" "1 20"; do set -- $c; [ -f $M/tio$1-$2.dat ] || $T $M/tio$1-$2.dat $1 $2; done
# baselines (per-ray files for pairing)
$S base  $R $G --save $P/base --out $O
$S p15   $R $G --p 1.5 --save $P/p15 --out $O
$S p3    $R $G --p 3 --save $P/p3 --out $O
# tapers
for w in 0.05 0.25 1; do $S ti$w $R $G --model $M/ti$w.dat --pair $P/base --out $O; done
for w in 1 5 20; do $S to$w $R $G --model $M/to$w.dat --pair $P/base --out $O; done
for c in "0.05 1" "0.25 5" "1 20"; do set -- $c; $S tio$1-$2 $R $G --model $M/tio$1-$2.dat --pair $P/base --out $O; done
# sharp displacements with the same removed column (tools/science09_edges.py describe)
$S di0.05 $R $G --rin 6.0272 --pair $P/base --out $O
$S di0.25 $R $G --rin 6.1335 --pair $P/base --out $O
$S di1    $R $G --rin 6.4971 --pair $P/base --out $O
$S do1    $R $G --rout 199.5001 --pair $P/base --out $O
$S do5    $R $G --rout 197.5038 --pair $P/base --out $O
$S do20   $R $G --rout 190.0644 --pair $P/base --out $O
# source disabled at the baseline opacity over the taper bands
$S si0.25 $R $G --srcin 0.25 --pair $P/base --out $O
$S si1    $R $G --srcin 1 --pair $P/base --out $O
$S so5    $R $G --srcout 5 --pair $P/base --out $O
$S so20   $R $G --srcout 20 --pair $P/base --out $O
# profile tails: decisive cases
for p in 15 3; do
  pv=$([ $p = 15 ] && echo 1.5 || echo 3)
  $S p$p-ti1     $R $G --p $pv --model $M/ti1.dat --pair $P/p$p --out $O
  $S p$p-to20    $R $G --p $pv --model $M/to20.dat --pair $P/p$p --out $O
  $S p$p-tio1-20 $R $G --p $pv --model $M/tio1-20.dat --pair $P/p$p --out $O
  $S p$p-ti0.25  $R $G --p $pv --model $M/ti0.25.dat --pair $P/p$p --out $O
  $S p$p-to5     $R $G --p $pv --model $M/to5.dat --pair $P/p$p --out $O
done
echo GRID DONE
