#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p results
g++ -std=c++17 -fopenmp -O3 -Wall -Wextra code/atmosphere.cpp -o atm
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-7}
measure(){ time ./atm code/model.dat survey "$3" "$4" "$5" "$6" <"code/$2.txt" >"results/$1.csv"; echo "$1 done"; }
measure coarse probes 384 1024 .04 0
measure medium probes 384 1024 .02 0
measure small probes 384 1024 .01 0
measure tiny probes 384 1024 .005 0
measure orbit probes 384 2048 .01 0
measure main radii 768 1024 .0125 0
measure low radii 512 1024 .02 0
measure absorption radii 512 1024 .02 1
measure dense dense 512 1024 .02 0
