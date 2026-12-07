#!/bin/bash
# 2026-12-07 CPU: rule-21 hybrids (9 grid points; fusion tuned on full train per point, as rule 11)
cd ~/semeval-reteco/reteco-research/scripts
D=../../reteco_data_v11; K=../../RETECO/starter_kit; R=../research/runs_v13; PY=~/semeval-reteco/.venv/bin/python
until grep -q "R21_SEARCH_DONE" $R/logs/queue_1207b.log 2>/dev/null; do sleep 20; done
C=""; DC=""
for k in 1 2 4; do for w in 1 2 4; do C="$C 2a_hist3qa__r21k${k}w${w}"; DC="$DC 2a_hist3qa__r21w${w}"; done; done
echo "=== $(date +%H:%M:%S) hybrid $C"
$PY hybrid.py --track 2 --conditions $C --dense-cond $DC --bm25 $R/r21/bm25/runs --dense $R/r21/dense/runs --data $D --kit $K --out $R/r21/hybrid.json 2>&1 | grep -E "^== |linear\*|Error|Traceback"
echo "=== $(date +%H:%M:%S) R21_HYBRID_DONE"
