# ver.sh NAME GITREF|work : freeze a version for mfull.py, production build without experiment knobs
set -e
V=/mnt/d/IU/.cache/ver/$1; rm -rf $V; mkdir -p $V ~/seam-next/run/ver-$1
if [ $2 = work ]; then cp -r /mnt/d/IU/engine $V/; else git -C /mnt/d/IU archive $2 engine | tar x -C $V; fi
rm -rf $V/engine/__pycache__ ~/seam-next/run/ver-$1/engine; cp -r $V/engine ~/seam-next/run/ver-$1/
g++ -std=c++17 -O3 -ffast-math -static -march=x86-64-v3 ~/seam-next/run/ver-$1/engine/nest.cpp -o $V/nest; ls -d $V/*
