#!/usr/bin/env python3
"""Rule 21 (LOG 2026-12-07 13:46): more weight to the current question at the 2a-history hybrid stage.

Texts per turn (Hb, same generations as the main 2a pipeline): c = the current question (2a_current text),
H = the 2a_history_qfirst text with the leading current question removed (the history alone; empty on turn 1),
r / h = the Hb reason / hyde generations.

  BM25   `<cond>__r21k<k>`: c repeated k times, then H, r, h (newline-joined); k = 1 is exactly the "q\\nr\\nh" text
  dense  `<cond>__r21w<w>`: norm(w * e_q(c) + e_q(H) + e_q(r) + e_d(h)) (no e_q(H) term when H is empty)

Output: <out>/{bm25,dense}/runs/t2_<dom>_<split>_<name>.tsv (depth 1000, sha1 ties) plus BM25 links
`<cond>__r21k<k>w<w>` so that hybrid.py / reason_rerank.py see one condition per grid point (dense via --dense-cond).
With --strip-answers every text is built from the answer-free turn (history.without_answers) — the M0 analogue.

    python3 rule21_search.py --data ../../reteco_data_v11 --kit ../../RETECO/starter_kit --llm ../research/runs_v13/llm/t2 \
        --emb ../research/runs_v12/emb --out ../research/runs_v13/r21
"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from week1_run import write_run  # noqa: E402
from bm25s_run import build, ndcg_fn, search  # noqa: E402
from dense_index import T2, domain_dir  # noqa: E402
from dense_search import GpuIndex, evaluate, plan  # noqa: E402
from embed_models import load_encoder  # noqa: E402
from llm_expand import inputs as llm_inputs, key_of  # noqa: E402
from qexp_search import load_gen, norm  # noqa: E402
import tiebreak  # noqa: E402


def split_q(cur, qfirst):
    """qfirst = (cur + newline + history).strip() (dense_search.plan) -> history alone."""
    assert qfirst.startswith(cur), (cur[:60], qfirst[:60])
    return qfirst[len(cur):].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--kit", required=True)
    ap.add_argument("--llm", required=True)
    ap.add_argument("--emb", required=True)
    ap.add_argument("--model", default="bge-base")
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--cond", default="2a_hist3qa", help="LLM input condition (generations)")
    ap.add_argument("--wq", nargs="+", type=int, default=[1, 2, 4])
    ap.add_argument("--k", nargs="+", type=int, default=[1, 2, 4])
    ap.add_argument("--depth", type=int, default=1000)
    ap.add_argument("--domains", nargs="+", default=["all"])
    ap.add_argument("--out", required=True)
    tiebreak.add_arg(ap)
    a = ap.parse_args()
    tiebreak.set_mode(a.tiebreak)
    ndcg = ndcg_fn(a.kit)
    doms = T2 if a.domains == ["all"] else a.domains
    gen = {p: load_gen(a.llm, p) for p in ("reason", "hyde")}
    body = {(dom, sp, qid): b for dom, sp, qid, b in llm_inputs(a.data, 2, a.cond)}
    bdir, ddir = os.path.join(a.out, "bm25", "runs"), os.path.join(a.out, "dense", "runs")
    os.makedirs(bdir, exist_ok=True)
    os.makedirs(ddir, exist_ok=True)
    rpath = os.path.join(a.out, "results.json")
    results = json.load(open(rpath)) if os.path.exists(rpath) else []
    done = {(r["domain"], r["split"], r["run"]) for r in results}
    enc = load_encoder(a.model, a.max_len)
    stats = {"missing_generations": 0, "turns": 0, "turns_empty_history": 0}
    for dom in doms:
        names = [f"{a.cond}__r21k{k}" for k in a.k] + [f"{a.cond}__r21w{w}" for w in a.wq]
        if all((dom, sp, n) in done for sp in ("train", "dev") for n in names):
            continue
        t0 = time.time()
        d = os.path.join(a.data, "track2_recor", dom)
        bm, ids = build(os.path.join(d, "documents.jsonl"), "doc_id", "lucene")
        gi = GpuIndex(domain_dir(a.emb, a.model, a.max_len, 2, dom))
        print(f"[{dom}] indexes ready ({time.time() - t0:.0f}s)", flush=True)
        for sp in ("train", "dev"):
            p = {name: (q, g) for name, q, g in plan(2, d, sp)}
            cur = dict(p["2a_current"][0])
            qf, gold = p["2a_history_qfirst"]
            qids = [qid for qid, _ in qf]
            c, H, r, h = {}, {}, {}, {}
            for qid, q in qf:
                c[qid] = cur[qid]
                H[qid] = split_q(cur[qid], q)
                k_ = body.get((dom, sp, qid))
                r[qid] = gen["reason"].get(key_of("reason", k_), "") if k_ else ""
                h[qid] = gen["hyde"].get(key_of("hyde", k_), "") if k_ else ""
                stats["missing_generations"] += (not r[qid]) + (not h[qid])
                stats["turns"] += 1
                stats["turns_empty_history"] += not H[qid]
            for k in a.k:
                name = f"{a.cond}__r21k{k}"
                if (dom, sp, name) in done:
                    continue
                bq = [(qid, "\n".join([c[qid]] * k + ([H[qid]] if H[qid] else []) + [r[qid], h[qid]])) for qid in qids]
                run = search(bm, ids, bq, "lucene", name, k=a.depth, threads=8)
                write_run(os.path.join(bdir, f"t2_{dom}_{sp}_{name}.tsv"), run, f"bm25-r21k{k}")
                mean, _ = evaluate(run, gold, ndcg)
                results.append({"domain": dom, "split": sp, "run": name, "system": "bm25", "n": len(gold),
                                "ndcg10": round(mean["ndcg10"], 4)})
                print(f"  {sp:<5} {name:<24} bm25 {mean['ndcg10']:.4f}", flush=True)
            ec = dict(zip(qids, enc.encode_queries([c[x] for x in qids]).astype(np.float32)))
            withh = [x for x in qids if H[x]]
            eH = dict(zip(withh, enc.encode_queries([H[x] for x in withh]).astype(np.float32))) if withh else {}
            er = dict(zip(qids, enc.encode_queries([r[x] for x in qids]).astype(np.float32)))
            eh = dict(zip(qids, enc.encode_docs([h[x] for x in qids]).astype(np.float32)))
            zero = np.zeros_like(next(iter(ec.values())))
            for w in a.wq:
                name = f"{a.cond}__r21w{w}"
                if (dom, sp, name) in done:
                    continue
                mat = norm(np.stack([w * ec[x] + eH.get(x, zero) + er[x] + eh[x] for x in qids]))
                hits = gi.search(mat.astype(np.float32), a.depth)
                run = dict(zip(qids, hits))
                write_run(os.path.join(ddir, f"t2_{dom}_{sp}_{name}.tsv"), run, f"dense-r21w{w}")
                mean, _ = evaluate(run, gold, ndcg)
                results.append({"domain": dom, "split": sp, "run": name, "system": "dense", "n": len(gold),
                                "ndcg10": round(mean["ndcg10"], 4)})
                print(f"  {sp:<5} {name:<24} dense {mean['ndcg10']:.4f}", flush=True)
            for k in a.k:  # one BM25 file name per grid point (links)
                for w in a.wq:
                    src = f"t2_{dom}_{sp}_{a.cond}__r21k{k}.tsv"
                    dst = os.path.join(bdir, f"t2_{dom}_{sp}_{a.cond}__r21k{k}w{w}.tsv")
                    if not os.path.lexists(dst):
                        os.symlink(src, dst)
        gi.free()
        del bm
        json.dump(results, open(rpath, "w"), indent=1)
    json.dump(stats, open(os.path.join(a.out, "search_stats.json"), "w"), indent=1)
    print(f"stats {stats}; wrote {rpath}", flush=True)


if __name__ == "__main__":
    main()
