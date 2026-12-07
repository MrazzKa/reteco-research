#!/usr/bin/env python3
"""D4 (LOG 2026-12-07 13:46; analysis, no choice): ReasonEmbed cost of a deeper pool.

For the submitted q+r+h hybrids (1a, 1b, 2a current, 2a history) and pool depths 50 / 100 / 200 / 500 / 1000: the
distinct documents ReasonEmbed must encode with a cold cache (per-domain union of the pools over all dev topics, as
on a test day), per topic, and the time at 7 and 10 documents/s (RESULTS AF), with the dev hybrid recall at the same
depth. The test size is not public: the test estimate is given per 1,000 topics (dev docs per topic; the per-domain
union grows sub-linearly with topics, so this is an upper bound for a larger test) and for a test the size of dev.
Pools in the submission order (n1_report.full_list).

    python3 d4_cost.py --root .. --data ../../reteco_data_v11 --out ../research/runs_v13/d4/cost.json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dense_index import T1, T2  # noqa: E402
from hybrid import Query, qrels_for, read_run  # noqa: E402
from n1_report import R, SPEC, full_list  # noqa: E402
import tiebreak  # noqa: E402

POOLS = (50, 100, 200, 500, 1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tiebreak.set_mode("sha1")
    rep = {"pools": POOLS, "speed_docs_per_s": [7, 10], "conditions": {}}
    for cname, (tr, qcond, rows) in SPEC.items():
        hpath, hcond, _ = rows["q+r+h"]
        hyb = json.load(open(os.path.join(a.root, R, hpath)))
        hc = hyb["conditions"][hcond]
        cfg = hc["systems"]["linear*"]["cfg"]
        bdir = os.path.join(a.root, hyb["bm25"].replace("../", "", 1))
        ddir = os.path.join(a.root, hyb["dense"].replace("../", "", 1))
        uni = {p: 0 for p in POOLS}
        rec = {p: [] for p in POOLS}
        topics = 0
        for dom in (T1 if tr == 1 else T2):
            gold = qrels_for(a.data, tr, dom, "dev", qcond)
            bm = read_run(os.path.join(bdir, f"t{tr}_{dom}_dev_{hcond}.tsv"))
            de = read_run(os.path.join(ddir, f"t{tr}_{dom}_dev_{hc['dense_condition']}.tsv"))
            u = {p: set() for p in POOLS}
            dr = {p: [] for p in POOLS}
            for q, g in sorted(gold.items()):
                lst = full_list(Query(bm.get(q, []), de.get(q, [])), cfg)
                for p in POOLS:
                    u[p].update(lst[:p])
                    dr[p].append(len(set(lst[:p]) & g) / len(g))
            topics += len(gold)
            for p in POOLS:
                uni[p] += len(u[p])
                rec[p].append(sum(dr[p]) / len(dr[p]))
            del bm, de
        c = {"dev_topics": topics, "hybrid_cfg": cfg}
        for p in POOLS:
            n = uni[p]
            per = n / topics
            c[f"pool{p}"] = {"dev_distinct_docs": n, "docs_per_topic": round(per, 1),
                             "dev_hours_at_7": round(n / 7 / 3600, 2), "dev_hours_at_10": round(n / 10 / 3600, 2),
                             "per_1000_topics_hours_at_7": round(per * 1000 / 7 / 3600, 2),
                             "per_1000_topics_hours_at_10": round(per * 1000 / 10 / 3600, 2),
                             "dev_recall": round(sum(rec[p]) / len(rec[p]), 4)}
        rep["conditions"][cname] = c
        print(cname, json.dumps({p: (c[f'pool{p}']['dev_distinct_docs'], c[f'pool{p}']['dev_hours_at_7'],
                                     c[f'pool{p}']['dev_recall']) for p in POOLS}), flush=True)
    tot = {p: sum(rep["conditions"][c][f"pool{p}"]["dev_distinct_docs"] for c in rep["conditions"]) for p in POOLS}
    rep["all_four_dev"] = {p: {"docs": tot[p], "hours_at_7": round(tot[p] / 7 / 3600, 1),
                               "hours_at_10": round(tot[p] / 10 / 3600, 1)} for p in POOLS}
    # what is actually submitted: 1a, 1b and 2a history (2a current is a fallback only)
    sub = {p: sum(rep["conditions"][c][f"pool{p}"]["dev_distinct_docs"] for c in ("1a", "1b", "2a_history")) for p in POOLS}
    rep["submitted_three_dev"] = {p: {"docs": sub[p], "hours_at_7": round(sub[p] / 7 / 3600, 1),
                                      "hours_at_10": round(sub[p] / 10 / 3600, 1)} for p in POOLS}
    print("all four", rep["all_four_dev"], "\nsubmitted three", rep["submitted_three_dev"])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(rep, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
