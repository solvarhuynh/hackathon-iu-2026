# build.sh NAME : compile the working tree of d:\IU as experiment build and as static build for Modal
set -e
mkdir -p ~/seam-next/run/src && rm -rf ~/seam-next/run/src/engine && cp -r /mnt/d/IU/engine ~/seam-next/run/src/
cd ~/seam-next/run/src
g++ -std=c++17 -O3 -ffast-math -Wall -Wextra -DLANE_EXP -march=native engine/nest.cpp -o ../../.cache/$1 &
g++ -std=c++17 -O3 -ffast-math -DLANE_EXP -static -march=x86-64-v3 engine/nest.cpp -o /mnt/d/IU/.cache/bin/$1 &
wait
ls -la ../../.cache/$1
