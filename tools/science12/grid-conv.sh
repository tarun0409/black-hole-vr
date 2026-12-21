#!/bin/bash
# SCIENCE-01/12 numerics at the key states (run from the repository root): bash tools/science12/grid-conv.sh CPU_DIR
# Angular (N = 1536), orbit (2048 per pi) and transfer (step and split) refinement of the reduced-column pair and its C = 1 partners.
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; M11=renders/refinements/SCIENCE-01/11/cpu/models; K=$C/conv
mkdir -p $K
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science12_survey.py"
KEY=tools/data/science08/key.txt
declare -A TAB=( [f70-C1]=$M11/f70 [skin70-C1]=$M11/skin70-t10 [f70-C0.1]=$M/f70-C0.1 [skin70-C0.1]=$M/skin70-C0.1 )
for n in ${CONV_CASES:-f70-C0.1 skin70-C0.1 f70-C1 skin70-C1}; do
  A="--model ${TAB[$n]}.dat --vprof ${TAB[$n]}.vprof --vsplit 1 --vblend 2"
  for s in ${SETS:-orb split n1536}; do
    case $s in
      n1536) $S "$n@n1536" $KEY 1536 1024 0.0125 $A --out $K;;
      orb) $S "$n@orb" $KEY 768 2048 0.0125 $A --out $K;;
      split) $S "$n@split" $KEY 768 1024 0.003125 $A --vdl 0.1 --vdx 0.05 --vmaxd 16 --out $K;;
    esac
  done
done
echo CONV DONE
