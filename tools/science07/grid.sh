#!/bin/bash
# SCIENCE-01/07 convergence grid. Run from the repository root: bash tools/science07/grid.sh OUT_DIR
set -euo pipefail
O=${1:?out dir}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
PY=.venv/Scripts/python
S="$PY -X utf8 tools/science07_survey.py"
R=tools/data/science06/radii.txt; D=tools/data/science06/dense.txt; K=tools/data/science07/key.txt
$S main    $R 768 1024 0.0125 --keep last,horizon,5rg,8rg,14rg --out $O
$S dense   $D 768 1024 0.0125 --out $O
$S n512    $R 512 1024 0.0125 --out $O
$S n1024   $R 1024 1024 0.0125 --out $O
$S n1536   $R 1536 1024 0.0125 --out $O
$S ds025   $R 768 1024 0.025 --out $O
$S ds00625 $R 768 1024 0.00625 --out $O
$S off25   $R 768 1024 0.0125 --offset 0.25 --out $O
$S off75   $R 768 1024 0.0125 --offset 0.75 --out $O
for s in 1 2 3 4; do $S jit$s $R 768 1024 0.0125 --offset -$s --out $O; done
$S ffc     $R 768 1024 0.0125 --ff 1 --ffmode 0 --out $O
$S ffe     $R 768 1024 0.0125 --ff 1 --ffmode 1 --out $O
$S orbit   $R 768 2048 0.0125 --out $O
$S k2048   $K 2048 1024 0.00625 --out $O
$S k3072   $K 3072 1024 0.0125 --out $O
$S k3072o  $K 3072 1024 0.0125 --offset 0.25 --out $O
echo GRID DONE
