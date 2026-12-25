# floorcmp.sh SECONDS bin...: best floor plan at equal time on the easy training sheets
cd ~/seam-next
go() { SEAMNEST_LANE_DEBUG=1 FLOOR_SEC=$3 timeout 30 .cache/$2 < run/in45/$1.txt 2>&1 >/dev/null | awk -v f=$1 -v b=$2 '/^floor plans/{print b,f,$5; exit}'; }
export -f go
s=$1; shift
for f in $(ls run/in45 | sed 's/.txt//' | awk 'NR%3==0'); do for b in $*; do echo $f $b $s; done; done | xargs -P 14 -n 3 bash -c 'go $0 $1 $2' > run/fc.txt
awk '$3>0{s[$1]+=$3;n[$1]++; v[$2,$1]=$3; F[$2]; B[$1]} $3<=0{print "none",$0} END{for(b in B)printf "%s n=%d mean %.1f\n",b,n[b],s[b]/n[b]; for(f in F){printf "%s",f; for(b in B)printf " %s:%.0f",b,v[f,b]; print ""}}' run/fc.txt
