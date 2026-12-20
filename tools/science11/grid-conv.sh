#!/bin/bash
# SCIENCE-01/11 numerics at the key states (run from the repository root): bash tools/science11/grid-conv.sh CPU_DIR
# The constant-support (f70) and matched-skin (skm70) tables under one changed setting at a time (the main surveys are the base setting);
# the thinnest skin (skin70-t3) and the longest tail (f80) under the window, integration and table-mesh settings.
# SETS selects settings (default all but n1536, which needs about 4x the memory and runs alone: SETS=n1536).
set -euo pipefail
C=${1:?cpu dir}; M=$C/models; K=$C/conv
mkdir -p $K
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
S=".venv/Scripts/python -X utf8 tools/science11_survey.py"
KEY=tools/data/science08/key.txt
SETS=${SETS:-"ds off25 pad15 split blend0 orb"}
run() {   # case setting
  local n=$1 s=$2 T="--model $M/$1.dat --vprof $M/$1.vprof"
  local A="$T --vsplit 1 --vblend 1"
  case $s in
    n1536) $S "$n@n1536" $KEY 1536 1024 0.0125 $A --out $K;;
    ds) $S "$n@ds" $KEY 768 1024 0.00625 $A --out $K;;
    orb) $S "$n@orb" $KEY 768 2048 0.0125 $A --out $K;;
    off25) $S "$n@off25" $KEY 768 1024 0.0125 --offset 0.25 $A --out $K;;
    pad15) $S "$n@pad15" $KEY 768 1024 0.0125 --pad 1.5 $A --out $K;;
    split) $S "$n@split" $KEY 768 1024 0.003125 $A --vdl 0.1 --vdx 0.05 --vmaxd 16 --out $K;;
    blend0) $S "$n@blend0" $KEY 768 1024 0.0125 $T --vsplit 1 --out $K;;
    table) $S "$n@table" $KEY 768 1024 0.0125 --model $M/$n-n12k.dat --vprof $M/$n-n12k.vprof --vsplit 1 --vblend 1 --out $K;;
  esac
}
for n in ${CONV_CASES:-f70 skm70}; do for s in $SETS; do run $n $s; done; done
for n in ${THIN_CASES:-skin70-t3 f80}; do for s in ${THIN_SETS:-pad15 split table}; do run $n $s; done; done
echo CONV DONE
