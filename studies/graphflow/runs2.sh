#!/bin/bash
# Second part of the GraphFlow study runs (after the default spaces of 075/062/c1/c2/c3).
# Usage: runs2.sh <directory holding venv-<tag>> <output directory> [pid to wait for]
set -u
V=$1; O=$2
[ $# -gt 2 ] && while kill -0 $3 2>/dev/null; do sleep 20; done
cd $(dirname $0)
run() { echo "$(date +%T) start $* free=$(df --output=avail -BG $O | tail -1)"; $V/venv-$1/bin/python run.py $1 $2 $3 $4 $O/$2-$1-B$3$5.jsonl 16 ${6:-all} 2>>$O/progress.log; echo "$(date +%T) done $*"; }
run base default 6 20000 "" all
run 075 any 6 20000 "" all
run 062 any 6 20000 "" all
run c1 any 6 20000 "-identity" identity
run 075 any 6 20000 "-identity" identity
run c2 any 6 20000 "-identity" identity
run 075 groups 4 20000 "-identity" identity
run c1 groups 4 20000 "-identity" identity
run c3 groups 4 20000 "-identity" identity
