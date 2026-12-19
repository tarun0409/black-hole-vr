#!/bin/bash
# SCIENCE-01/08 variant grid. Run from the repository root: bash tools/science08/grid.sh OUT_DIR
set -euo pipefail
O=${1:?out dir}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science08_survey.py"
R=tools/data/science06/radii.txt; D=tools/data/science06/dense.txt; K=tools/data/science08/key.txt
G="768 1024 0.0125"
$S base   $R $G --keep last,1.25rg,horizon,5rg,14rg --out $O
$S p3     $R $G --p 3 --keep last,1.25rg --out $O
$S p15    $R $G --p 1.5 --keep last,1.25rg --out $O
$S p3m    $R $G --p 3 --matched 1 --out $O
$S p15m   $R $G --p 1.5 --matched 1 --out $O
$S p2m    $R $G --p 2 --matched 1 --out $O
$S proper $R $G --length 1 --out $O
$S rot1   $R $G --rot 1 --out $O
$S rot2   $R $G --rot 2 --out $O
$S shp    $R $G --rot 3 --eta 0.05 --out $O
$S shm    $R $G --rot 3 --eta -0.05 --out $O
$S dense  $D $G --out $O
$S dense-p15 $D $G --p 1.5 --out $O
$S dense-p3  $D $G --p 3 --out $O
# numerical checks at the key states
$S k-p2m-eps15  $K $G --p 2 --matched 1 --eps 1e-15 --out $O
$S k-p15-eps15  $K $G --p 1.5 --eps 1e-15 --out $O
$S k-base-n1536 $K 1536 1024 0.0125 --out $O
$S k-base-ds    $K 768 1024 0.00625 --out $O
$S k-base-orb   $K 768 2048 0.0125 --out $O
$S k-base-off25 $K $G --offset 0.25 --out $O
$S k-base-jit1  $K $G --offset -1 --out $O
$S k-base-jit2  $K $G --offset -2 --out $O
$S k-p15-n1536  $K 1536 1024 0.0125 --p 1.5 --out $O
$S k-p15-ds     $K 768 1024 0.00625 --p 1.5 --out $O
$S k-p15-off25  $K $G --p 1.5 --offset 0.25 --out $O
$S k-p15-jit1   $K $G --p 1.5 --offset -1 --out $O
$S k-base-n3072 $K 3072 1024 0.0125 --out $O
$S k-p15-n3072  $K 3072 1024 0.0125 --p 1.5 --out $O
echo GRID DONE
