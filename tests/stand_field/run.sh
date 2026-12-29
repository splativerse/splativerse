#!/bin/sh
set -eu
src=$(dirname "$0")
ray=${2:-../ray}
export BLOCK_FIELD_OUTPUT=${1:?Choose a new directory for the stand survey}
mkdir -p "$(dirname "$BLOCK_FIELD_OUTPUT")"
mkdir "$BLOCK_FIELD_OUTPUT"
c++ -O2 -std=c++17 -I"$ray/src/parametric" "$src/../block_field/terrain.cpp" \
    "$ray/build/libray_land.a" -lQt6Gui -lQt6Core -o "$BLOCK_FIELD_OUTPUT/terrain"
python3 -B "$src/stand.py"
