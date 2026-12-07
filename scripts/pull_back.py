#!/usr/bin/env python3
"""D3a (LOG 2026-12-07 13:46; analysis, no choice): how often does the history pull the ranking back?

Track 2, turns with turn >= 2. A "pull at k": the top k of the run holds a document that is gold for an EARLIER turn
of the same conversation but not gold for the current turn ("earlier-turn gold"). Earlier turns' gold is read here
only, for the analysis; no system reads it. Recycled gold = the current gold shares a document with an earlier turn's
gold; new gold = it does not.

Runs: TREC files (`name=path/{dom}.txt`) or reason_rerank score dumps (`name=dump:path.json[:none]`, the final order
or, with `:none`, the hybrid order of the pool; dev topics only).

    python3 pull_back.py --data ../../reteco_data_v11 --kit ../../RETECO/starter_kit --out ../research/runs_v13/d3/pull.json \
        --run "main=../research/runs_v13/submit/dev_1116/2a_history_rr/{dom}.txt" ...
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
from hybrid import bootstrap  # noqa: E402

TURN = re.compile(r"^(.*)_turn_(\d+)$")


def qrels(path):
    g = defaultdict(set)
    with open(path) as f:
        for ln in f:
            if ln.strip():
                q, _, d, r = ln.split()
                if int(r) > 0:
                    g[q].add(d)
    return g


def read_trec(path):
    rows = defaultdict(list)
    with open(path) as f:
        for ln in f:
            if ln.strip():
                q, _, d, r, s, _ = ln.split()
                rows[q].append((int(r), d))
    return {q: [d for _, d in sorted(x)] for q, x in rows.items()}


def load_run(spec, dom, split):
    if spec.startswith("dump:"):
        parts = spec[5:].split(":")
        dump = json.load(open(parts[0]))
        key = "none" if len(parts) > 1 and parts[1] == "none" else "scores"
        return {q: [d for d, _ in x] for q, x in dump[key][split].get(dom, {}).items()}
    return read_trec(spec.format(dom=dom))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--kit", required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--run", action="append", required=True, help="name=spec")
    ap.add_argument("--errors", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "research",
                                                    "cases", "error_types_dev.json"))
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ndcg = ndcg_fn(a.kit)
    runs = [r.split("=", 1) for r in a.run]
    errs = json.load(open(a.errors))["subtasks"]["2a"]["items"]
    err_keys = {(e["domain"], e["qid"]) for e in errs}
    rep = {"definition": __doc__.split("\n\n")[1], "runs": {}}
    per_turn = {}
    for name, spec in runs:
        per_dom = {}
        rows = []
        for dom in T2:
            gold = qrels(os.path.join(a.data, "track2_recor", dom, f"qrels_{a.split}.txt"))
            run = load_run(spec, dom, a.split)
            conv = defaultdict(dict)
            for q in gold:
                m = TURN.match(q)
                conv[m.group(1)][int(m.group(2))] = q
            pdom = []
            for c, turns in conv.items():
                for t, q in turns.items():
                    if t < 2 or q not in run:
                        continue
                    earlier = set().union(*[gold[turns[u]] for u in turns if u < t])
                    pullset = earlier - gold[q]
                    lst = run[q]
                    rec = {"domain": dom, "qid": q, "turn": t, "recycled": bool(gold[q] & earlier),
                           "ndcg10": ndcg(lst, gold[q], 10),
                           "pull3": len(set(lst[:3]) & pullset), "pull10": len(set(lst[:10]) & pullset),
                           "first_pull_rank": next((i for i, d in enumerate(lst[:50], 1) if d in pullset), None),
                           "labelled_error": (dom, q) in err_keys}
                    pdom.append(rec)
            per_dom[dom] = pdom
            rows += pdom
        per_turn[name] = {(r["domain"], r["qid"]): r for r in rows}

        def share(sel, key):
            xs = [r for r in rows if sel(r)]
            return {"n": len(xs), "share": round(sum(r[key] > 0 for r in xs) / max(len(xs), 1), 4)}

        def mean_ndcg(sel):
            xs = [r["ndcg10"] for r in rows if sel(r)]
            return {"n": len(xs), "ndcg10": round(sum(xs) / max(len(xs), 1), 4)}

        out = {"turns_ge2": len(rows),
               "pull3": share(lambda r: True, "pull3"), "pull10": share(lambda r: True, "pull10"),
               "pull3_macro": round(sum(sum(r["pull3"] > 0 for r in v) / len(v) for v in per_dom.values() if v)
                                    / sum(1 for v in per_dom.values() if v), 4),
               "pull10_macro": round(sum(sum(r["pull10"] > 0 for r in v) / len(v) for v in per_dom.values() if v)
                                     / sum(1 for v in per_dom.values() if v), 4),
               "mean_pulled_docs_top10": round(sum(r["pull10"] for r in rows) / len(rows), 3),
               "ndcg_all_ge2": mean_ndcg(lambda r: True),
               "ndcg_with_pull3": mean_ndcg(lambda r: r["pull3"] > 0),
               "ndcg_without_pull3": mean_ndcg(lambda r: r["pull3"] == 0),
               "ndcg_with_pull10": mean_ndcg(lambda r: r["pull10"] > 0),
               "ndcg_without_pull10": mean_ndcg(lambda r: r["pull10"] == 0),
               "by_gold": {}}
        for lab, sel in (("recycled", lambda r: r["recycled"]), ("new", lambda r: not r["recycled"])):
            out["by_gold"][lab] = {"pull3": share(sel, "pull3"), "pull10": share(sel, "pull10"),
                                   "ndcg_with_pull10": mean_ndcg(lambda r, s=sel: s(r) and r["pull10"] > 0),
                                   "ndcg_without_pull10": mean_ndcg(lambda r, s=sel: s(r) and r["pull10"] == 0),
                                   "ndcg_with_pull3": mean_ndcg(lambda r, s=sel: s(r) and r["pull3"] > 0),
                                   "ndcg_without_pull3": mean_ndcg(lambda r, s=sel: s(r) and r["pull3"] == 0)}
        le = [r for r in rows if r["labelled_error"]]
        out["labelled_2a_errors"] = {"in_turns_ge2": len(le), "of": len(errs),
                                     "pull3": sum(r["pull3"] > 0 for r in le), "pull10": sum(r["pull10"] > 0 for r in le),
                                     "topics_pull10": sorted(f"{r['domain']}/{r['qid']}" for r in le if r["pull10"] > 0)}
        rep["runs"][name] = out
        print(f"[{name}] turns {len(rows)}  pull@3 {out['pull3']['share']:.3f}  pull@10 {out['pull10']['share']:.3f}  "
              f"nDCG with/without pull@10 {out['ndcg_with_pull10']['ndcg10']:.3f}/{out['ndcg_without_pull10']['ndcg10']:.3f}  "
              f"recycled pull@10 {out['by_gold']['recycled']['pull10']['share']:.3f} new {out['by_gold']['new']['pull10']['share']:.3f}  "
              f"labelled {out['labelled_2a_errors']}", flush=True)
    # paired: pull@10 indicator difference between runs and the first run (bootstrap within domain)
    first = runs[0][0]
    rep["pull10_diff_vs_first"] = {}
    for name, _ in runs[1:]:
        common = sorted(set(per_turn[first]) & set(per_turn[name]))
        da, db = defaultdict(list), defaultdict(list)
        for k in common:
            da[k[0]].append(float(per_turn[name][k]["pull10"] > 0))
            db[k[0]].append(float(per_turn[first][k]["pull10"] > 0))
        rep["pull10_diff_vs_first"][name] = bootstrap(da, db, n=a.boot)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(rep, open(a.out, "w"), indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
