date +%H:%M:%S; pgrep -af "contestport|exp_run" | head -3 | cut -c1-140
cd ~/seam-base; L=.cache/port152.log; ls -la --time-sync $L 2>/dev/null; stat -c '%y' $L; grep -c '"file"' $L; tail -2 $L | cut -c1-200
nice -n 15 ~/seamnest/.venv/bin/python /mnt/d/IU/local/research/exp/collect.py .cache/col-partial.csv ~/seamnest/.cache/race48.log ~/seamnest/.cache/race48 .cache/port152.log .cache/port152
