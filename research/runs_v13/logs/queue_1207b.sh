#!/bin/bash
# 2026-12-07 GPU chain: rule-21 search, D1 history r/h, D2 M0 finals + reranker, D1 ReasonEmbed, rule-21 ReasonEmbed.
cd ~/semeval-reteco/reteco-research/scripts
D=../../reteco_data_v11; K=../../RETECO/starter_kit; R=../research/runs_v13; E=../research/runs_v12/emb; PY=~/semeval-reteco/.venv/bin/python
step() { echo "=== $(date +%H:%M:%S) $*"; "$@" 2>&1 | grep -vE "Warning|Loading weights|warn\(|^\s+(train|dev)  "; echo "=== exit ${PIPESTATUS[0]}"; }
rr() {
  for i in $(seq 1 5); do
    echo "=== $(date +%H:%M:%S) attempt $i: $*"
    $PY reason_rerank.py --backend bnb --bits 4 --batch 4 --chunk 2000 --pool 50 \
      --data $D --kit $K --out $R/reason "$@" 2>&1 \
      | grep -vE "Warning|warn\(|Loading weights" && [ ${PIPESTATUS[0]} -eq 0 ] && return 0
    sleep 30
  done
  echo "FAILED $*"
}
until grep -q "ALLDONE" $R/logs/queue_1207a.log; do sleep 20; done
T0=$(date +%s)
# rule 21 search (GPU: bge-base), then the CPU queue fuses the 9 points
step $PY rule21_search.py --data $D --kit $K --llm $R/llm/t2 --emb $E --out $R/r21
echo "=== $(date +%H:%M:%S) R21_SEARCH_DONE"
# D1: history r / h runs and hybrid
step $PY qexp_search.py --data $D --kit $K --track 2 --cond 2a_hist3qa --query-cond 2a_history_qfirst --variants r h --llm $R/llm/t2 --model bge-base --max-len 512 --emb $E --out $R/hist/t2
echo "=== $(date +%H:%M:%S) D1_SEARCH_DONE"
# D2: M0 finals (research caches), train subsample and dev
$PY submit.py --stages --variants 2a_history_noans --data $R/a2/data_ref --split trainsub --out $R/d2/sub_trainsub 2>&1 | grep -E "Error|Traceback|Assertion"
$PY submit.py --stages --variants 2a_history_noans --data $D --split dev --out $R/d2/sub_dev 2>&1 | grep -E "Error|Traceback|Assertion"
$PY - <<'PY'
import json
R = "../research/runs_v13/d2"
d = {"scores": {"train": json.load(open(f"{R}/sub_trainsub/2a_history_noans__finals.json")),
                "dev": json.load(open(f"{R}/sub_dev/2a_history_noans__finals.json"))}}
print({sp: sum(len(v) for v in x.values()) for sp, x in d["scores"].items()})
json.dump(d, open(f"{R}/m0_finals.json", "w"))
PY
step $PY llm_rerank.py --model qwen3-reranker-0.6b --bits 16 --cond 2a_history_noans --name 2a_history_noans --scores $R/d2/m0_finals.json --data $D --kit $K --out $R/rerank
echo "=== $(date +%H:%M:%S) D2_RERANK_DONE"
step $PY hybrid.py --track 2 --conditions 2a_hist3qa__r 2a_hist3qa__h --bm25 $R/hist/t2/bm25/runs --dense $R/hist/t2/dense/runs --data $D --kit $K --out $R/hist/t2/hybrid_d1.json
rr --track 2 --conditions 2a_hist3qa__r --query-cond 2a_hist3qa --name d1_2ah_r --hybrid $R/hist/t2/hybrid_d1.json --bm25 $R/hist/t2/bm25/runs --dense $R/hist/t2/dense/runs --save-scores $R/scores/d1_2ah_r.json
rr --track 2 --conditions 2a_hist3qa__h --query-cond 2a_hist3qa --name d1_2ah_h --hybrid $R/hist/t2/hybrid_d1.json --bm25 $R/hist/t2/bm25/runs --dense $R/hist/t2/dense/runs --save-scores $R/scores/d1_2ah_h.json
for v in r h; do
  rr --track 2 --conditions 2a_current__$v --query-cond 2a_current --name d1_2a_$v --hybrid $R/qexp/t2/hybrid_2a_current.json --bm25 $R/qexp/t2/bm25/runs --dense $R/qexp/t2/dense/runs --save-scores $R/scores/d1_2a_$v.json
done
echo "=== $(date +%H:%M:%S) D1_T2_DONE"
# rule 21: ReasonEmbed over the best hybrid point (full-train linear*)
until grep -q "R21_HYBRID_DONE" $R/logs/queue_1207c.log; do sleep 20; done
BEST=$($PY - <<'PY'
import json
h = json.load(open("../research/runs_v13/r21/hybrid.json"))
best = max(h["conditions"], key=lambda c: (h["conditions"][c]["systems"]["linear*"]["train_macro"], c == "2a_hist3qa__r21k1w1"))
print(best)
PY
)
echo "=== rule 21 best point: $BEST"
rr --track 2 --conditions $BEST --query-cond 2a_hist3qa --name r21_best --hybrid $R/r21/hybrid.json --bm25 $R/r21/bm25/runs --dense $R/r21/dense/runs --save-scores $R/scores/r21_best.json
echo "=== $(date +%H:%M:%S) R21_RE_DONE"
for v in r h; do
  n=$v
  rr --track 1 --conditions 1a__$v --query-cond 1a --name d1_1a_$n --hybrid $R/qexp/t1/hybrid_1a.json --bm25 $R/qexp/t1/bm25/runs --dense $R/qexp/t1/dense/runs --save-scores $R/scores/d1_1a_$n.json
  rr --track 1 --conditions 1b_query+step__$v --query-cond 1b_query+step --name d1_1b_$n --hybrid $R/qexp/t1/hybrid_1b.json --bm25 $R/qexp/t1/bm25/runs --dense $R/qexp/t1/dense/runs --save-scores $R/scores/d1_1b_$n.json
done
echo "=== $(date +%H:%M:%S) ALLDONE $(( $(date +%s) - T0 )) s"
