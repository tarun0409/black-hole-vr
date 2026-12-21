#!/bin/bash
# SCIENCE-01/13 film consequence for P and E with the solved spectra (run from the repository root): bash tools/science13/film.sh CPU_DIR
# Screen: the opening, R ~ 14, 5, 2, 1.25, 1 r_g and the last frame at N = 384 for the four transfer structures.
# Film: 21 states at N = 768 for the C = 0.1 skin pair and the unsupported C = 1 control (per-ray files at the key states).
set -euo pipefail
C=${1:?cpu dir}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-14}
F=".venv/Scripts/python -X utf8 tools/science13_film.py"
if [ -z "${FILM_ONLY:-}" ]; then
  for c in ${SCREEN_CASES:-none-C1 f70-C1 skin70-C0.1 skinmu-C0.1}; do $F $C/screen $c tools/science12/screen-radii.txt 384; done
fi
if [ -z "${SCREEN_ONLY:-}" ]; then
  for c in ${FILM_CASES:-skin70-C0.1 skinmu-C0.1 none-C1}; do $F $C/film $c tools/data/science06/radii.txt 768 --save-rays; done
fi
echo FILM DONE
