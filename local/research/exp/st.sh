cd ~/seamnest; nproc; free -g | head -2; uptime
ps aux | grep -E "nest|sparrow|exp_" | grep -v grep | head
git status --short; git branch --show-current
ls -la .cache/ | head -60
for f in .cache/hard-s*.log; do echo "== $f"; tail -4 $f; done
ls .cache/hard-s* -d
