#!/bin/bash
# Smoke code: the order-erasure checks of one engine version, pinned to cores 80-95 with taskset.
# Usage: run_checks.sh <venv-dir> <tag> <outdir>
set -e
export PYTHONHASHSEED=0 NPROC=16
V=$1; T=$2; O=$3
cd $(dirname $0)
PY=$V/bin/python
taskset -c 80-95 $PY order_check.py docs 6 20000 $O/out-docs-$T-B6.jsonl
ENGINE_MUTANT=firstmsg taskset -c 80-95 $PY order_check.py docs 6 20000 $O/out-docs-$T-B6-enginemutant.jsonl
ENGINE_MUTANT=firstmsg taskset -c 80-95 $PY order_check.py four 6 20000 $O/out-four-$T-B6-enginemutant.jsonl
taskset -c 80-95 $PY order_check.py four 6 20000 $O/out-four-$T-B6.jsonl
taskset -c 80-95 $PY order_check.py four-any 6 20000 $O/out-fourany-$T-B6.jsonl
taskset -c 80-95 $PY order_check.py four-groups 4 20000 $O/out-fourgroups-$T-B4.jsonl
