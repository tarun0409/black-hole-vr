#!/bin/bash
# SCIENCE-01/11 tracer tables (run from the repository root): bash tools/science11/tables.sh CPU_DIR
# Relaxation solutions for every model row (tools/science11_structure.py table); the zero-force control is the /10 table (reused by hash).
set -euo pipefail
C=${1:?cpu dir}; M=$C/models
mkdir -p $M
T=".venv/Scripts/python -X utf8 tools/science11_structure.py"
[ -f $M/f0r.json ] || $T table $M f0r --f 0 --xmax 10   # relaxation f = 0 (checked against the /10 shooting table)
mk() { [ -f $M/$1.json ] || $T table $M "$@"; }                  # skip tables already built
for f in 25 50 70 80; do mk f$f --f 0.$f; done                  # constant fractions (controls, not magnetic models)
mk skin70-t10 --skin 0.70,10,2,0                                 # support concentrated above tau ~ 10
mk skin70-t3 --skin 0.70,3,2,0
mk skin70-t100 --skin 0.70,100,2,0
$T match $M skm70 $M/f70.json --skin 0.70,10,2,0                 # the skin law matched row by row to the f = 0.7 depth-one height
$T hgauss $M hg70 $M/f70.json                                    # the Gaussian at the same depth-one heights (inferred support labelled)
$T table $M f70-in40w20 --f 0.70 --inner 40,20                    # support only inside ~40-60 r_g
$T table $M f70-out40w20 --f 0.70 --outer 40,20                   # support only outside
$T table $M f70-rel --f 0.70 --gravity rel                        # relativistic vertical gravity
echo TABLES DONE
