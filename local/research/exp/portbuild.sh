rm -rf ~/portcheck && mkdir -p ~/portcheck/.cache && cd ~/portcheck && cp -r ~/seam-base/{engine,tests,scripts,models,pyproject.toml} . 2>/dev/null
cp /mnt/d/IU/local/research/port/engine/* engine/; cp /mnt/d/IU/local/research/port/tests/* tests/
mkdir -p data/iu && ln -s ~/seamnest/data/iu/train data/iu/train
nice -n 19 g++ -std=c++17 -O3 -ffast-math -Wall -Wextra engine/nest.cpp -o .cache/nest 2>&1 | grep -E "warning|error" | head; ls -la .cache/nest
~/seamnest/.venv/bin/ruff check engine tests
grep -c '"file"' ~/seam-base/.cache/port152.log; tail -1 ~/seam-base/.cache/port152.log
