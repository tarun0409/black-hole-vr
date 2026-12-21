#!/bin/bash
# SCIENCE-01/12 reduced-column tracer tables (run from the repository root): bash tools/science12/tables.sh CPU_DIR
# tools/science12_column.py table: tau0 x C at fixed H, F0, Q; relaxation solutions for every row. C = 1 tables are the /10 and /11 tables.
set -euo pipefail
C=${1:?cpu dir}; M=$C/models
mkdir -p $M
T=".venv/Scripts/python -X utf8 tools/science12_column.py"
mk() { [ -f $M/$1.json ] || $T table $M "$@"; }
for c in ${CS:-0.1 0.04 0.3}; do
  mk none-C$c $c none
  mk f70-C$c $c f70
  mk skin70-C$c $c skin70-t10
  mk skinmu-C$c $c skin70-mu
done
mk f70-Cin0.1 1 f70 --inner 0.1,15,10          # column reduced to 0.1 only inside 15 r_g (the simulations' steady region), back to 1 by 25 r_g
echo TABLES DONE
