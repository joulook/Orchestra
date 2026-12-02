#!/bin/bash
# The first set of runs of the GraphFlow study. Usage: runs.sh <directory holding venv-<tag>> <output directory>
# Each tag's venv must have autogen-agentchat; tags: 075 062 base c1 c2 c3. Pin cores outside (taskset).
set -u
V=$1; O=$2
cd $(dirname $0)
run() { echo "$(date +%T) start $*"; $V/venv-$1/bin/python run.py $1 $2 $3 20000 $O/$2-$1-B$3.jsonl 16 2>>$O/progress.log; echo "$(date +%T) done $*"; }
for t in 075 062 base c1 c2 c3; do run $t docs 6; done
for t in 075 062 c1 c2 c3 base; do run $t default 6; done
for t in 075 062 c1; do run $t any 6; done
for t in 075 c1 c3; do run $t groups 4; done
