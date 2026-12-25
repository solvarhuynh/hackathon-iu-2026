# probe.sh BINARY SECONDS FROM TO GREP [ENV=VAL ...] : run sheets FROM..TO of dense.txt in parallel, print matching debug lines
cd ~/seam-next; B=$1; S=$2; A=$3; Z=$4; G=$5; shift 5; mkdir -p run/din; D=/mnt/d/IU/local/research/exp/wide
[ -f run/din/ok-$S ] || { .venv/bin/python $D/mkin.py $S run/din < <(tr -d '\r' < $D/dense.txt); rm -f run/din/ok-*; touch run/din/ok-$S; }
sed -n "$A,${Z}p" $D/dense.txt | tr -d '\r' | cut -d' ' -f1 | env "$@" xargs -P 14 -I{} sh -c "$B < run/din/{}.txt 2>&1 >/dev/null | grep '$G' | sed 's/^/{} /'"
