#!/bin/bash
# SCIENCE-01/09 numerical checks at the key states: each decisive case and the baseline under one changed setting at a time
# (angular grid N, path step ds, orbit step, shifted nodes, jittered nodes, search padding, the refined radial table).
# Survey names are CASE@SETTING. Run from the repository root: bash tools/science09/grid-conv.sh OUT_DIR MODELS_DIR
set -euo pipefail
O=${1:?out dir}; M=${2:?models dir}
mkdir -p $O
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
PY=".venv/Scripts/python -X utf8"
S="$PY tools/science09_survey.py"; T="$PY tools/science09_edges.py taper"
K=tools/data/science08/key.txt
for c in "1 0" "0 20" "1 20" "0.25 0" "0 5"; do set -- $c; [ -f $M/refined-t$1-$2.dat ] || $T $M/refined-t$1-$2.dat $1 $2 $M/refined.dat; done
model() { case $1 in base) echo "";; ti1) echo "--model $M/ti1.dat";; to20) echo "--model $M/to20.dat";; tio1-20) echo "--model $M/tio1-20.dat";;
                     ti0.25) echo "--model $M/ti0.25.dat";; to5) echo "--model $M/to5.dat";; esac; }
rmodel() { case $1 in base) echo "--model $M/refined.dat";; ti1) echo "--model $M/refined-t1-0.dat";; to20) echo "--model $M/refined-t0-20.dat";;
                      tio1-20) echo "--model $M/refined-t1-20.dat";; ti0.25) echo "--model $M/refined-t0.25-0.dat";; to5) echo "--model $M/refined-t0-5.dat";; esac; }
for c in base ti1 to20 tio1-20 ti0.25 to5; do
  $S "$c@n1536" $K 1536 1024 0.0125 $(model $c) --out $O
  $S "$c@ds"    $K 768 1024 0.00625 $(model $c) --out $O
  $S "$c@orb"   $K 768 2048 0.0125 $(model $c) --out $O
  $S "$c@off25" $K 768 1024 0.0125 --offset 0.25 $(model $c) --out $O
  $S "$c@jit1"  $K 768 1024 0.0125 --offset -1 $(model $c) --out $O
  $S "$c@pad15" $K 768 1024 0.0125 --pad 1.5 $(model $c) --out $O
  $S "$c@table" $K 768 1024 0.0125 $(rmodel $c) --out $O
done
echo CONV DONE
