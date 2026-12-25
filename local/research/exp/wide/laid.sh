cd ~/seam-next; go() { LANE_SHOW=1 SEAMNEST_LANE_DEBUG=1 timeout 12 .cache/t3 < run/in15/$1.txt 2>&1 >/dev/null | grep ^LAID | sed "s/^/$1 /"; }; export -f go
ls run/in15 | sed 's/.txt//' | xargs -P 14 -I{} bash -c 'go {}' > run/laid.txt; .venv/bin/python /mnt/d/IU/local/research/exp/wide/fit.py
