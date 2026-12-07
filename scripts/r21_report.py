#!/usr/bin/env python3
"""Rule 21 (LOG 2026-12-07 13:46): report and decision — more weight to the current question at the hybrid stage.

Reads the 9-point hybrid report (`r21/hybrid.json`), the base Hb hybrid (`hist/t2/hybrid.json`, 2a_hist3qa__q+r+h),
the ReasonEmbed report entries / score dumps of the best point (`r21_best`) and of the base (`2ah_hybrid`), and the
dev qrels for the first-turn / recycled-gold / new-gold breakdown. Decision: best point final − base final on the
rule-8 train subsample ≥ +0.005 and paired bootstrap lower bound > 0 (within domain, 10,000, seed 20260921).

    python3 r21_report.py --runs ../research/runs_v13 --data ../../reteco_data_v11 --kit ../../RETECO/starter_kit \
        --out ../research/runs_v13/r21/report.json
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bm25s_run import ndcg_fn  # noqa: E402
from dense_index import T2  # noqa: E402
from final_1110 import macro_ci  # noqa: E402
from hybrid import Query, bootstrap, qrels_for, read_run  # noqa: E402
from tie_study import fused, order  # noqa: E402
import tiebreak  # noqa: E402

TURN = re.compile(r"^(.*)_turn_(\d+)$")
BASE_HYB = ("hist/t2/hybrid.json", "2a_hist3qa__q+r+h")


def per_topic(dump, key, sp, data, ndcg):
    out = {}
    for dom in T2:
        if dom not in dump[key][sp]:
            continue
        gold = qrels_for(data, 2, dom, sp, "2a_current")
        out[dom] = {q: ndcg([d for d, _ in dump[key][sp][dom][q]], gold[q], 10) for q in sorted(dump[key][sp][dom])}
    return out


def lists(pt):
    return {d: [v[q] for q in sorted(v)] for d, v in pt.items()}


def groups(data, dom, sp):
    """qid -> first / recycled / new (dev qrels; earlier turns' gold read for the analysis only)."""
    gold = qrels_for(data, 2, dom, sp, "2a_current")
    conv = defaultdict(dict)
    for q in gold:
        m = TURN.match(q)
        conv[m.group(1)][int(m.group(2))] = q
    g = {}
    for turns in conv.values():
        for t, q in turns.items():
            if t < 2:
                g[q] = "first"
            else:
                earlier = set().union(*[gold[turns[u]] for u in turns if u < t])
                g[q] = "recycled" if gold[q] & earlier else "new"
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--kit", required=True)
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--best-name", default="r21_best")
    ap.add_argument("--base-name", default="2ah_hybrid")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ndcg = ndcg_fn(a.kit)
    R = a.runs
    hyb = json.load(open(f"{R}/r21/hybrid.json"))["conditions"]
    base = json.load(open(f"{R}/{BASE_HYB[0]}"))["conditions"][BASE_HYB[1]]
    rep = {"base_hybrid": {"cfg": base["systems"]["linear*"]["cfg"], "train": base["systems"]["linear*"]["train_macro"],
                           "dev": base["systems"]["linear*"]["dev_macro"]}, "grid": {}}
    btr, bdv = base["train_per_topic"]["linear*"], base["dev_per_topic"]["linear*"]
    for cond, c in sorted(hyb.items()):
        m = re.search(r"r21k(\d+)w(\d+)$", cond)
        k, w = int(m.group(1)), int(m.group(2))
        s = c["systems"]
        row = {"k": k, "w_q": w, "cfg": s["linear*"]["cfg"], "train": s["linear*"]["train_macro"],
               "dev": s["linear*"]["dev_macro"], "bm25_train": s["bm25"]["train_macro"], "bm25_dev": s["bm25"]["dev_macro"],
               "dense_train": s["dense"]["train_macro"], "dense_dev": s["dense"]["dev_macro"],
               "delta_train_vs_base_hybrid": bootstrap(c["train_per_topic"]["linear*"], btr, n=a.boot),
               "delta_dev_vs_base_hybrid": bootstrap(c["dev_per_topic"]["linear*"], bdv, n=a.boot)}
        rep["grid"][cond] = row
        print(f"k {k} w_q {w}: hybrid train {row['train']:.4f} dev {row['dev']:.4f}  (bm25 {row['bm25_train']:.4f}/"
              f"{row['bm25_dev']:.4f}, dense {row['dense_train']:.4f}/{row['dense_dev']:.4f})  {row['cfg']['norm']} "
              f"a {row['cfg']['alpha']}  Δtrain {row['delta_train_vs_base_hybrid']['diff']:+.4f}", flush=True)
    best = max(rep["grid"], key=lambda c: (rep["grid"][c]["train"], c.endswith("k1w1")))
    rep["best_point"] = best
    rr = json.load(open(f"{R}/reason/t2_reasonembed-4b.json"))
    if a.best_name in rr:
        bd = json.load(open(f"{R}/scores/{a.best_name}.json"))
        sd = json.load(open(f"{R}/scores/{a.base_name}.json"))
        fin = {}
        for sp in ("train", "dev"):
            pb, ps = per_topic(bd, "scores", sp, a.data, ndcg), per_topic(sd, "scores", sp, a.data, ndcg)
            hb = per_topic(bd, "none", sp, a.data, ndcg)
            assert {d: sorted(v) for d, v in pb.items()} == {d: sorted(v) for d, v in ps.items()}, "topic sets differ"
            mb, cb = macro_ci(lists(pb))
            ms, cs = macro_ci(lists(ps))
            fin[sp] = {"best": mb, "best_ci": cb, "base": ms, "base_ci": cs, "best_hybrid_pool50": round(macro_ci(lists(hb))[0], 4),
                       "delta": bootstrap(lists(pb), lists(ps), n=a.boot)}
            if sp == "dev":
                grp = {}
                for lab in ("first", "recycled", "new"):
                    xb, xs = [], []
                    for dom in pb:
                        g = groups(a.data, dom, sp)
                        xb += [pb[dom][q] for q in pb[dom] if g[q] == lab]
                        xs += [ps[dom][q] for q in ps[dom] if g[q] == lab]
                    grp[lab] = {"n": len(xb), "best": round(sum(xb) / len(xb), 4), "base": round(sum(xs) / len(xs), 4)}
                fin[sp]["groups_mean_over_turns"] = grp
        row = rr[a.best_name]
        fin["reasonembed_way"] = row["best_on_train"]
        d = fin["train"]["delta"]
        fin["adopted"] = d["diff"] >= 0.005 and d["ci95"][0] > 0
        rep["final"] = fin
        print(f"best point {best}: final train {fin['train']['best']:.4f} vs base {fin['train']['base']:.4f} "
              f"Δ {d}  dev {fin['dev']['best']:.4f} vs {fin['dev']['base']:.4f} Δ {fin['dev']['delta']}  "
              f"adopted={fin['adopted']}  groups {fin['dev']['groups_mean_over_turns']}", flush=True)
    # analysis: every grid point (and the base hybrid) on dev by turn group, with the pull share at the hybrid stage
    tiebreak.set_mode("sha1")
    pts = {"base (one vector)": (f"{R}/hist/t2/bm25/runs", BASE_HYB[1], f"{R}/hist/t2/dense/runs", base["dense_condition"],
                                 base["systems"]["linear*"]["cfg"])}
    for cond, x in rep["grid"].items():
        pts[f"k{x['k']} w{x['w_q']}"] = (f"{R}/r21/bm25/runs", cond, f"{R}/r21/dense/runs", hyb[cond]["dense_condition"], x["cfg"])
    gstat = {}
    for lab, (bd, bc, dd, dc, cfg) in pts.items():
        acc = defaultdict(list)
        for dom in T2:
            gold = qrels_for(a.data, 2, dom, "dev", "2a_current")
            g = groups(a.data, dom, "dev")
            bm = read_run(f"{bd}/t2_{dom}_dev_{bc}.tsv")
            de = read_run(f"{dd}/t2_{dom}_dev_{dc}.tsv")
            conv = defaultdict(dict)
            for q in gold:
                m_ = TURN.match(q)
                conv[m_.group(1)][int(m_.group(2))] = q
            for turns in conv.values():
                for t, q in turns.items():
                    lst = [d for d, _ in order(fused(Query(bm.get(q, []), de.get(q, [])), cfg))][:10]
                    acc[g[q]].append(ndcg(lst, gold[q], 10))
                    if t >= 2:
                        earlier = set().union(*[gold[turns[u]] for u in turns if u < t]) - gold[q]
                        acc["pull10_" + g[q]].append(float(bool(set(lst) & earlier)))
        gstat[lab] = {k: {"n": len(v), "mean": round(sum(v) / len(v), 4)} for k, v in acc.items()}
        print(f"  {lab:<18} " + "  ".join(f"{k} {v['mean']:.4f}" for k, v in sorted(gstat[lab].items())), flush=True)
    rep["dev_groups_hybrid"] = gstat
    pull = os.path.join(R, "d3", "pull_r21.json")
    if os.path.exists(pull):
        rep["pull"] = json.load(open(pull))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(rep, open(a.out, "w"), indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
