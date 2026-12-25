# tunecmp.sh "bin:ENV=V,ENV=V" ... : plan cost, first draft and best draft after 15 s
cd ~/seam-next
.venv/bin/python /mnt/d/IU/local/research/exp/wide/mkin.py 15 run/in15 < <(tr -d '\r' < /mnt/d/IU/local/research/exp/wide/easy.txt)
go() { f=$1; b=${2%%:*}; e=$(echo "${2#*:}" | tr ',' ' '); env $e SEAMNEST_LANE_DEBUG=1 .cache/$b < run/in15/$f.txt 2>&1 >/dev/null | awk -v f=$f -v b="$2" '/^plan kinds/{c=$7} /^tune/{t=$4">"$6; ev=$8} /^start/{st=$5} /^evals/{x=$NF} END{print b,f,c+0,(t?t:"-"),st+0,x+0,ev+0}'; }
export -f go
for f in $(ls run/in15 | sed 's/.txt//' | awk 'NR%3==0'); do for b in $*; do echo $f $b; done; done | xargs -P 14 -n 2 bash -c 'go $0 $1' > run/tc.txt
awk '$5>0{a[$1]+=$5; z[$1]+=$6; n[$1]++; r[$2]=r[$2]" | "$3" "$4" "$5" "$6" "$7} END{for(b in n)printf "%s n=%d first draft %.1f best %.1f\n",b,n[b],a[b]/n[b],z[b]/n[b]; for(f in r)print f,r[f]}' run/tc.txt
