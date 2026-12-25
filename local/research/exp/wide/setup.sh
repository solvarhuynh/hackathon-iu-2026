set -e
cd ~/seam-next
D=/mnt/d/IU/local/research/exp/wide
git checkout -q engine
mkdir -p .cache
F="-std=c++17 -O3 -ffast-math -DLANE_EXP"
sed -i 's/#ifdef SEAMNEST_RESEARCH\r\?$/&/' engine/lanes.hpp
python3 $D/patch1.py .; python3 $D/patch2.py .; python3 $D/patch3.py .; python3 $D/patch4.py .; python3 $D/patch5.py .; python3 $D/patch6.py .
g++ $F engine/nest.cpp -o .cache/nest-x & 
g++ $F -march=native engine/nest.cpp -o .cache/nest-d &
wait

cp $D/bench.py bench.py
