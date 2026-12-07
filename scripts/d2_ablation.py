#!/usr/bin/env python3
"""D2 (LOG 2026-12-07 13:43; analysis, no choice): stage ablation of 2a history WITHOUT answers (input M0).

Stages on the same topics (rule-8 train subsample = the M0 train-subsample topics; all dev):
  1. BM25 on the answer-free history text (rule-14 `2a_history_qonly_qfirst` text, runs histq `2a_hist3q__q`)
  2. + dense: hybrid of that text (rule-14 H0q hybrid, fusion tuned on full train)
  3. + LLM (q+r+h): the M0 hybrid stage (submit.py --stages `2a_history_noans__hybrid`, frozen fusion)
  4. + ReasonEmbed top 50 = M0 (`2a_history_noans`)
  5. + reranker (Qwen3-Reranker-0.6B over the top 20; weight best on train, llm_rerank.py cond 2a_history_noans)
Each stage: macro nDCG@10 with a 95% bootstrap interval; Δ to the previous stage (paired, within domain). The AE
column with answers is read from ablation_1110.json. Also checks that the stage-1 text equals the q text of M0.

    python3 d2_ablation.py --runs ../research/runs_v13 --data ../../reteco_data_v11 --kit ../../RETECO/starter_kit \
        --out ../research/runs_v13/d2/ablation_noans.json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bm25s_run import ndcg_fn  # noqa: E402
from dense_index import T2  # noqa: E402
from final_1110 import macro_ci  # noqa: E402
from hybrid import Query, bootstrap, qrels_for, read_run  # noqa: E402
from tie_study import fused, order  # noqa: E402
import history as H  # noqa: E402
import tiebreak  # noqa: E402


def read_trec(path):
    rows = {}
    with open(path) as f:
        for ln in f:
            if ln.strip():
                q, _, d, r, _, _ = ln.split()
                rows.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(x)] for q, x in rows.items()}


def text_check(data):
    """Stage-1 text (rule 14 qonly_qfirst) vs the q text submit.py builds for M0 (without_answers + hist_text)."""
    from submit import hist_text
    same = tot = 0
    diff = []
    for dom in T2:
        for sp in ("train", "dev"):
            bench = json.load(open(os.path.join(data, "track2_recor", dom, f"benchmark_{sp}.json"), encoding="utf-8"))
            bench = [bench] if isinstance(bench, dict) else bench
            for c in bench:
                for t in c["turns"]:
                    a = H.qonly_qfirst(t)
                    t2 = H.without_answers(t)
                    b = (t2["query"] + "\n" + hist_text(t2).strip()).strip()
                    tot += 1
                    same += a == b
                    if a != b and len(diff) < 3:
                        diff.append([dom, sp, c["id"], t["turn_id"], a[:200], b[:200]])
    return {"turns": tot, "identical": same, "examples_differing": diff}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--kit", required=True)
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tiebreak.set_mode("sha1")
    ndcg = ndcg_fn(a.kit)
    R = a.runs
    fin = json.load(open(f"{R}/d2/m0_finals.json"))["scores"]
    rr = json.load(open(f"{R}/rerank/rule16_2a_history_noans_qwen3-reranker-0.6b.json"))
    hq = json.load(open(f"{R}/histq/t2/hybrid.json"))["conditions"]["2a_hist3q__q"]
    hcfg, hdc = hq["systems"]["linear*"]["cfg"], hq["dense_condition"]
    subdir = {"train": f"{R}/d2/sub_trainsub", "dev": f"{R}/d2/sub_dev"}
    labels = ["BM25 (answer-free history text)", "+ dense: hybrid H0q", "+ LLM q+r+h (M0 hybrid stage)",
              "+ ReasonEmbed top 50 (= M0)", "+ reranker (Qwen3-Reranker-0.6B, top 20)"]
    res = {lab: {} for lab in labels}
    for sp in ("train", "dev"):
        for lab in labels:
            res[lab][sp] = {}
        for dom in T2:
            if dom not in fin[sp]:
                continue
            qids = sorted(fin[sp][dom])
            gold = qrels_for(a.data, 2, dom, sp, "2a_current")
            pre = f"t2_{dom}_{sp}"
            bm = read_run(f"{R}/histq/t2/bm25/runs/{pre}_2a_hist3q__q.tsv")
            de = read_run(f"{R}/histq/t2/dense/runs/{pre}_{hdc}.tsv")
            hyb_m0 = read_trec(f"{subdir[sp]}/2a_history_noans__hybrid/{dom}.txt")
            m0 = read_trec(f"{subdir[sp]}/2a_history_noans/{dom}.txt")
            res[labels[0]][sp][dom] = [ndcg([d for d, _ in bm.get(q, [])], gold[q], 10) for q in qids]
            res[labels[1]][sp][dom] = [ndcg([d for d, _ in order(fused(Query(bm.get(q, []), de.get(q, [])), hcfg))],
                                            gold[q], 10) for q in qids]
            res[labels[2]][sp][dom] = [ndcg(hyb_m0[q], gold[q], 10) for q in qids]
            res[labels[3]][sp][dom] = [ndcg(m0[q], gold[q], 10) for q in qids]
            # the reranker report's per-topic lists are in sorted(qid) order of the same dump
            res[labels[4]][sp][dom] = rr[f"{sp}_per_topic_best"][dom]
            # check: M0 final from the dump order == the M0 run file
            chk = rr[f"{sp}_per_topic_none"][dom]
            assert all(abs(x - y) < 1e-9 for x, y in zip(chk, res[labels[3]][sp][dom])), (sp, dom)
    out = {"stages": {}, "reranker": {"best_on_train": rr["best_on_train"], "adopted_by_rule16_margin": rr["adopted"],
                                      "train_bootstrap_best_minus_none": rr["train_bootstrap_best_minus_none"],
                                      "dev_bootstrap_best_minus_none": rr["dev_bootstrap_best_minus_none"],
                                      "pairs": rr.get("pairs"), "scored_new": rr.get("scored_new")},
           "h0q_hybrid_cfg": hcfg, "text_check": text_check(a.data)}
    prev = None
    for lab in labels:
        row = {}
        for sp in ("train", "dev"):
            m, ci = macro_ci(res[lab][sp])
            row[sp] = {"macro": round(m, 4), "ci95": ci, "n": sum(len(v) for v in res[lab][sp].values())}
            if prev:
                row[sp]["delta_prev"] = bootstrap(res[lab][sp], res[prev][sp], n=a.boot)
        out["stages"][lab] = row
        print(f"{lab:<44} train {row['train']['macro']:.4f} dev {row['dev']['macro']:.4f}"
              + (f"  Δ train {row['train']['delta_prev']}  Δ dev {row['dev']['delta_prev']}" if prev else ""), flush=True)
        prev = lab
    # with answers (RESULTS AE)
    ae = json.load(open(f"{R}/ablation_1110.json"))
    out["with_answers_AE"] = ae.get("2a_history", ae)
    print("text check", {k: v for k, v in out["text_check"].items() if k != "examples_differing"})
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
