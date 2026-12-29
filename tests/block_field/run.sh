#!/bin/sh
# Usage from the application checkout: sh tests/block_field/run.sh OUTPUT [RAY [WOODLAND]]
set -eu
src=$(dirname "$0")
ray=${2:-../ray}
export BLOCK_FIELD_OUTPUT=${1:?Choose a new directory for the block survey}
mkdir "$BLOCK_FIELD_OUTPUT"
c++ -O2 -std=c++17 -I"$ray/src/parametric" "$src/terrain.cpp" \
    "$ray/build/libray_land.a" -lQt6Gui -lQt6Core -o "$BLOCK_FIELD_OUTPUT/terrain"
python3 -B "$src/measure.py"
python3 -B "$src/population.py"
python3 -B "$src/source.py"
if [ "$#" -eq 3 ]; then
    python3 -B "$src/check_walk.py" "$3"
fi
