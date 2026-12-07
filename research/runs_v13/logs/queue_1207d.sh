#!/bin/bash
# 2026-12-07 rule 21 (analysis, if time allows): ReasonEmbed query with the current question twice, over the best point
cd ~/semeval-reteco/reteco-research/scripts
D=../../reteco_data_v11; K=../../RETECO/starter_kit; R=../research/runs_v13; PY=~/semeval-reteco/.venv/bin/python
until grep -q "ALLDONE" $R/logs/queue_1207b.log; do sleep 20; done
BEST=$(grep "rule 21 best point" $R/logs/queue_1207b.log | awk '{print $NF}')
echo "=== $(date +%H:%M:%S) best $BEST"
$PY reason_rerank.py --backend bnb --bits 4 --batch 4 --chunk 2000 --pool 50 --data $D --kit $K --out $R/reason \
  --track 2 --conditions $BEST --query-cond 2a_hist3qa_q2 --name r21_best_q2 --hybrid $R/r21/hybrid.json \
  --bm25 $R/r21/bm25/runs --dense $R/r21/dense/runs --save-scores $R/scores/r21_best_q2.json 2>&1 | grep -vE "Warning|warn\(|Loading weights"
echo "=== $(date +%H:%M:%S) ALLDONE"
