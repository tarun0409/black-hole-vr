#!/bin/bash
# SCIENCE-01/10 numerics at the key states (run from the repository root): bash tools/science10/grid-conv.sh CPU_DIR
# The solved profile under one changed setting at a time. The Gaussian at the same settings is the /09 convergence set
# (renders/refinements/SCIENCE-01/09/cpu/conv/base@SETTING: the tabulated Gaussian equals it to 1e-9).
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; K=$C/conv
mkdir -p $K
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science10_survey.py"
KEY=tools/data/science08/key.txt
A="--model $M/solved.dat --vprof $M/solved.vprof --vsplit 1"
$S "solved@n1536" $KEY 1536 1024 0.0125 $A --out $K
$S "solved@ds" $KEY 768 1024 0.00625 $A --out $K
$S "solved@orb" $KEY 768 2048 0.0125 $A --out $K
$S "solved@off25" $KEY 768 1024 0.0125 --offset 0.25 $A --out $K
$S "solved@jit1" $KEY 768 1024 0.0125 --offset -1 $A --out $K
$S "solved@pad15" $KEY 768 1024 0.0125 --pad 1.5 $A --out $K
$S "solved@split" $KEY 768 1024 0.003125 $A --vdl 0.1 --vdx 0.05 --vmaxd 16 --out $K
$S "solved@nosplit" $KEY 768 1024 0.0125 --model $M/solved.dat --vprof $M/solved.vprof --out $K
$S "solved@table" $KEY 768 1024 0.0125 --model $M/solved-refined.dat --vprof $M/solved-refined.vprof --vsplit 1 --out $K
echo CONV DONE
