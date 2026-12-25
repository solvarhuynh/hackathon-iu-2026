cd ~/seam-next; mkdir -p run/in run/rich
D=/mnt/d/IU/local/research/exp/wide
.venv/bin/python $D/mkin.py 14 run/in < <(tr -d '\r' < $D/easy.txt)
for f in run/in/*.txt; do b=$(basename $f .txt); echo $b; done | xargs -P 12 -I{} sh -c 'LANE_RICH=run/rich/{}.txt .cache/nest-d < run/in/{}.txt > /dev/null'
for f in 902 105 499; do echo $f $(cut -d" " -f1,4 run/rich/set_000$f.txt | sort | uniq -c | tr "\n" ";"); done
