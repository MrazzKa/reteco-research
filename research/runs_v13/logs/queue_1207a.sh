#!/bin/bash
# 2026-12-07 D0: 2a_auto with the new config on the synthetic answer-free test release (dev without answers)
cd ~/semeval-reteco/reteco-research/scripts
D=../../reteco_data_v11; K=../../RETECO/starter_kit; R=../research/runs_v13; PY=~/semeval-reteco/.venv/bin/python
T0=$(date +%s)
$PY submit.py --variants 2a_auto --data $R/n3/rel_noans --split test --out $R/d0/sub_noans 2>&1 | grep -E "^\[2a_auto\]|Error|Traceback|Assertion"
$PY score_submission.py --sub $R/d0/sub_noans --variants 2a_auto 2a_history_noans --data $D --kit $K --out $R/d0/check_auto_noans.json 2>&1 | grep "=="
echo "=== $(date +%H:%M:%S) ALLDONE $(( $(date +%s) - T0 )) s"
