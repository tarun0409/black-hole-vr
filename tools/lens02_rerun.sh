#!/usr/bin/env bash
# LENS-01/02: rerun every study that the non-finite fix (756c62d) affects, one GPU process at a time.
# Run from the project root in Git Bash: bash tools/lens02_rerun.sh
set -u
cd "$(dirname "$0")"
P=../.venv/Scripts/python.exe
L=../renders/refinements/LENS-01/02
step() { echo "== $(date +%H:%M:%S) $*"; "$@"; echo "   exit $?"; }
step $P lens02_uniform.py > $L/uniform-run.log 2>&1
step $P lens02_checks.py replay seam > $L/checks-run.log 2>&1
for state in distant intermediate cut-14rg strong-field photon-sphere horizon interior; do
  keys="lens-point lens-finite F0-8x8 lens-point-8x8 summary"
  [ "$state" = distant ] && keys="F0 $keys"
  for key in $keys; do
    step $P lens02_capture.py $state $key > $L/frames/$state-$key.log 2>&1
  done
done
step $P lens02_flicker.py > $L/flicker-run.log 2>&1
for view in cut-14rg strong-field photon-sphere horizon late; do
  step $P lens02_motion.py --review-clip $view > $L/motion/$view.log 2>&1
done
echo "== $(date +%H:%M:%S) all done"
