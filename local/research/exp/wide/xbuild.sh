# xbuild.sh NAME [static] : compile the experiment copy .cache/engine-knobs for WSL, or statically for Modal
set -e
R=~/seam-next/run/x-$1$2; rm -rf $R; mkdir -p $R ~/seam-next/.cache; cp /mnt/d/IU/.cache/engine-knobs/*.?pp $R/
if [ "$2" = static ]; then g++ -std=c++17 -O3 -ffast-math -DLANE_EXP -static -march=x86-64-v3 $R/nest.cpp -o /mnt/d/IU/.cache/bin/$1
else g++ -std=c++17 -O3 -ffast-math -DLANE_EXP -march=native $R/nest.cpp -o ~/seam-next/.cache/$1; fi; echo built $1
