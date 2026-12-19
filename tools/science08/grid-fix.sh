#!/bin/bash
# SCIENCE-01/08: rerun of every non-Gaussian survey after the profile-curvature fix of the chord correction (and the baseline as a check).
set -euo pipefail
O=${1:?out dir}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science08_survey.py"
R=tools/data/science06/radii.txt; D=tools/data/science06/dense.txt; K=tools/data/science08/key.txt
G="768 1024 0.0125"
$S base-recheck $R $G --out $O
$S p3     $R $G --p 3 --keep last,1.25rg --out $O
$S p15    $R $G --p 1.5 --keep last,1.25rg --out $O
$S p3m    $R $G --p 3 --matched 1 --out $O
$S p15m   $R $G --p 1.5 --matched 1 --out $O
$S p2m    $R $G --p 2 --matched 1 --out $O
$S combo  $R $G --p 1.5 --length 1 --rot 3 --eta -0.05 --out $O
$S combo-light $R $G --p 3 --length 1 --rot 3 --eta 0.05 --out $O
$S dense-p15 $D $G --p 1.5 --out $O
$S dense-p3  $D $G --p 3 --out $O
$S dense-combo $D $G --p 1.5 --length 1 --rot 3 --eta -0.05 --out $O
$S k-p2m-eps15  $K $G --p 2 --matched 1 --eps 1e-15 --out $O
$S k-p15-eps15  $K $G --p 1.5 --eps 1e-15 --out $O
$S k-p15-n1536  $K 1536 1024 0.0125 --p 1.5 --out $O
$S k-p15-ds     $K 768 1024 0.00625 --p 1.5 --out $O
$S k-p15-off25  $K $G --p 1.5 --offset 0.25 --out $O
$S k-p15-jit1   $K $G --p 1.5 --offset -1 --out $O
$S k-p15-n3072  $K 3072 1024 0.0125 --p 1.5 --out $O
$S k-p3-ds      $K 768 1024 0.00625 --p 3 --out $O
$S k-p3-n1536   $K 1536 1024 0.0125 --p 3 --out $O
echo FIX DONE
