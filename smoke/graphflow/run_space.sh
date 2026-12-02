#!/bin/bash
# Smoke code: the order-erasure check on the 4-node spaces.
# Usage: run_space.sh <python of a venv with autogen-agentchat> <tag> <output directory>
set -e
export PYTHONHASHSEED=0 NPROC=${NPROC:-16}
PY=$1; T=$2; O=$3
cd $(dirname $0)
$PY order_check.py four 6 20000 $O/out-four-$T-B6.jsonl
$PY order_check.py four-any 6 20000 $O/out-fourany-$T-B6.jsonl
