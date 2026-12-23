cd ~/seamnest
echo "== staged core"; git diff --cached --stat; git diff --cached engine/core.py
echo "== full core vs HEAD"; git diff HEAD engine/core.py
echo "== nest"; git diff HEAD engine/nest.cpp
wc -l engine/lanes.hpp engine/laneplan.hpp engine/race.py
cat engine/race.py
