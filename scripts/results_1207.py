#!/usr/bin/env python3
"""RESULTS sections of the 2026-12-07 session (called by make_results.py): X submission table of 2026-12-07 (M0 as
the answer-free run), AV "the history pulls back" (D3a), AW rule 21 (more weight to the current question), AX stage
ablation without answers (D2), AY ReasonEmbed cost by pool depth (D4). Query variants r / h (D1) extend AQ
(results_1123.py). Every number is read from a report under research/runs_v13; a section is skipped when its input
does not exist yet."""
import os

from results_week4 import f4, jload


def _b(b):
    if not b:
        return "–"
    return f"{b['diff']:+.4f} [{b['ci95'][0]:+.4f}, {b['ci95'][1]:+.4f}]"


def _ci(x):
    return f"[{f4(x[0])}, {f4(x[1])}]" if x else ""


def week10(root):
    R = os.path.join(root, "research", "runs_v13")
    L = ["# 2026-12-07: one answer-free system, r / h alone, ablation without answers, the history pull, rule 21, pool cost", "",
         "Supervisor's decisions of 23.11 and the organisers' answers of 26.11 / 05.12 are recorded in `research/LOG.md` "
         "(entry 2026-12-07 13:38). D1–D4 and rule 21 were written before their runs; D1–D4 are analyses without a choice.", ""]
    fin = jload(os.path.join(R, "final_1207.json"))
    if fin:
        L += ["## X. Submission systems (2026-12-07; answer-free run = M0; supersedes the 2026-11-16 table further down)", "",
              "Team CLU Lab. Supervisor, 23.11: one answer-free system — the main pipeline with every earlier answer removed "
              "(`2a_history_noans`, M0) is the 2a fallback and the `without_answers` branch of `2a_auto`; `2a_history_q` "
              "(H0q+RE) is unused. Dev = official qrels over the `scripts/submit.py` dev files (identical to the research "
              "numbers); 95% interval = bootstrap of the domain macro (10,000, seed 20260921). Train = rule-8 subsample.", "",
              "| sub-task | run | role | train | dev [95% CI] |", "| --- | --- | --- | ---: | --- |"]
        subl = lambda r: "1a" if r["query"] == "1a" else ("1b" if r["query"].startswith("1b") else "2a")
        role = lambda r: str(r["role"] or "")
        rank_ = lambda r: (subl(r), 0 if role(r).startswith("main") else (2 if role(r).startswith("unused") else 1), -(r["dev"] or 0))
        for r in sorted(fin["rows"], key=rank_):
            if role(r).startswith("unused"):
                continue
            L.append(f"| {subl(r)} | `{r['run_id']}` | {role(r)} | {f4(r['train'])} | {f4(r['dev'])} {_ci(r['dev_ci95'])} |")
        au = fin.get("auto_2a") or {}
        L += ["", f"Main 2a = `2a_auto`: per domain file, earlier answers present → `{au.get('with_answers')}`, otherwise → "
                  f"`{au.get('without_answers')}`. Unused: `2a_history_q` (dev 0.4802), `1a_p100`, `2a_nomaxp_p100`."]
        ck = jload(os.path.join(R, "d0", "check_auto_noans.json"))
        if ck:
            x = ck["2a_auto"]
            bad = sum(c["format_checker_exit"] != 0 for v in ck.values() for c in v["checks"].values())
            L += ["", f"Check on a synthetic answer-free test release (dev without answers): `2a_auto` chose "
                      f"`{au.get('without_answers')}` in every domain; official macro {f4(x['official_macro_ndcg10'])} "
                      f"(research {f4(x['research_dev'])}); format_checker failures: {bad}."]
        L += [""]
    p = jload(os.path.join(R, "d3", "pull.json"))
    if p:
        L += ["## AV. \"The history pulls back\": how often (D3a, analysis, no choice)", "",
              "Dev, turns ≥ 2. Pull at k = the top k holds a document that was gold for an earlier turn of the same "
              "conversation but is not gold for the current turn (earlier turns' gold is read only for this analysis). "
              "Recycled / new = the current gold does / does not share a document with an earlier turn's gold. Macro = "
              "mean over domains of the per-domain share.", "",
              "| system | turns | pull@3 | pull@10 | pull@10 macro | pulled docs in top 10 (mean) | nDCG@10 with / without pull@10 | "
              "recycled: pull@10 | new: pull@10 | new: nDCG with / without pull@10 | labelled 2a errors with pull@3 / @10 |",
              "| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- | --- |"]
        runs = dict(p["runs"])
        r21 = jload(os.path.join(R, "r21", "report.json"))
        if r21 and r21.get("pull"):
            for k, v in r21["pull"]["runs"].items():
                runs.setdefault(k, v)
        for k, x in runs.items():
            le = x["labelled_2a_errors"]
            nw = x["by_gold"]["new"]
            L.append(f"| {k} | {x['turns_ge2']} | {f4(x['pull3']['share'])} | {f4(x['pull10']['share'])} | "
                     f"{f4(x['pull10_macro'])} | {x['mean_pulled_docs_top10']:.2f} | "
                     f"{f4(x['ndcg_with_pull10']['ndcg10'])} ({x['ndcg_with_pull10']['n']}) / "
                     f"{f4(x['ndcg_without_pull10']['ndcg10'])} ({x['ndcg_without_pull10']['n']}) | "
                     f"{f4(x['by_gold']['recycled']['pull10']['share'])} ({x['by_gold']['recycled']['pull10']['n']}) | "
                     f"{f4(nw['pull10']['share'])} ({nw['pull10']['n']}) | {f4(nw['ndcg_with_pull10']['ndcg10'])} / "
                     f"{f4(nw['ndcg_without_pull10']['ndcg10'])} | {le['pull3']} / {le['pull10']} of {le['in_turns_ge2']} |")
        d = p.get("pull10_diff_vs_first") or {}
        if d:
            first = next(iter(p["runs"]))
            L += ["", f"Paired difference of the pull@10 share to `{first}` (bootstrap within domain): " +
                  "; ".join(f"{k} {_b(v)}" for k, v in d.items()) + "."]
        L += ["", "The 15 labelled 2a error topics (RESULTS AO) include 5 first turns, where a pull cannot exist; the other "
              "30 of the 45 labelled errors are Track-1 topics.", ""]
    r = jload(os.path.join(R, "r21", "report.json"))
    if r:
        b = r["base_hybrid"]
        L += ["## AW. Rule 21: more weight to the current question at the hybrid stage (2a history)", "",
              "c = current question, H = the history without it, r / h = the Hb generations. BM25 text = c × k, H, r, h; "
              "dense v = norm(w_q·e(c) + e(H) + e(r) + e_doc(h)). Fusion re-tuned on full train for each point (hybrid.py "
              "grid, as rule 11). Δ = paired bootstrap to the current Hb hybrid (one vector for q = c + H; "
              f"{b['cfg']['norm']} α {b['cfg']['alpha']}, train {f4(b['train'])} / dev {f4(b['dev'])}).", "",
              "| k | w_q | fusion | BM25 train / dev | dense train / dev | hybrid train | hybrid dev | Δ train [95% CI] | Δ dev [95% CI] |",
              "| ---: | ---: | --- | --- | --- | ---: | ---: | --- | --- |"]
        for cond, x in sorted(r["grid"].items(), key=lambda kv: (kv[1]["k"], kv[1]["w_q"])):
            mark = " **(best on train)**" if cond == r["best_point"] else ""
            L.append(f"| {x['k']} | {x['w_q']}{mark} | {x['cfg']['norm']} α {x['cfg']['alpha']} | {f4(x['bm25_train'])} / "
                     f"{f4(x['bm25_dev'])} | {f4(x['dense_train'])} / {f4(x['dense_dev'])} | {f4(x['train'])} | {f4(x['dev'])} | "
                     f"{_b(x['delta_train_vs_base_hybrid'])} | {_b(x['delta_dev_vs_base_hybrid'])} |")
        fn = r.get("final")
        if fn:
            L += ["", f"Final (best point + ReasonEmbed over its top 50, way {fn['reasonembed_way']} chosen on the rule-8 "
                      "subsample) vs `2a_history` (Hb + ReasonEmbed w 0.9):", "",
                  "| split | best point | 2a_history | Δ [95% CI] | best point, hybrid (pool 50) |", "| --- | --- | --- | --- | ---: |"]
            for sp in ("train", "dev"):
                x = fn[sp]
                L.append(f"| {sp} | {f4(x['best'])} {_ci(x['best_ci'])} | {f4(x['base'])} {_ci(x['base_ci'])} | {_b(x['delta'])} | "
                         f"{f4(x['best_hybrid_pool50'])} |")
            g = fn["dev"].get("groups_mean_over_turns")
            if g:
                L += ["", "Dev by turn group (mean over turns): " + "; ".join(
                    f"{k} ({v['n']}) {f4(v['best'])} vs {f4(v['base'])}" for k, v in g.items()) + "."]
            L += ["", f"Decision (rule 21: train Δ ≥ +0.005 and lower bound > 0): **{'adopted' if fn['adopted'] else 'not adopted'}**.", ""]
    d2 = jload(os.path.join(R, "d2", "ablation_noans.json"))
    ab = jload(os.path.join(R, "ablation_1110.json"))
    if d2:
        L += ["## AX. Stage ablation of 2a history without answers (D2, input M0; analysis, no choice)", "",
              "Same topics for every stage (train = rule-8 subsample 330, dev 858). Stage 1 text = current question + "
              f"history without answers (equal to the q text of M0 on {d2['text_check']['identical']} / "
              f"{d2['text_check']['turns']} turns). Reranker: Qwen3-Reranker-0.6B over the M0 top 20, weight chosen on "
              f"train ({d2['reranker']['best_on_train']}; the rule-16 margin would be "
              f"{'met' if d2['reranker']['adopted_by_rule16_margin'] else 'not met'}). Right: RESULTS AE with answers.", "",
              "| stage (no answers) | train [95% CI] | Δ train [95% CI] | dev [95% CI] | Δ dev [95% CI] | with answers: stage | dev | Δ dev |",
              "| --- | --- | --- | --- | --- | --- | ---: | --- |"]
        wa = ab["2a_history"]["rows"] if ab else []
        for i, (lab, x) in enumerate(d2["stages"].items()):
            w = wa[i] if i < len(wa) else None
            L.append(f"| {lab} | {f4(x['train']['macro'])} {_ci(x['train']['ci95'])} | {_b(x['train'].get('delta_prev'))} | "
                     f"{f4(x['dev']['macro'])} {_ci(x['dev']['ci95'])} | {_b(x['dev'].get('delta_prev'))} | "
                     + (f"{w['stage']} | {f4(w['dev'])} | {_b(w.get('dev_minus_prev'))} |" if w else "| | |"))
        L += [""]
    d4 = jload(os.path.join(R, "d4", "cost.json"))
    if d4:
        L += ["## AY. ReasonEmbed cost by pool depth (D4, analysis, no choice)", "",
              "Documents ReasonEmbed must encode with an empty cache (distinct per domain over all dev topics, as on a test "
              "day) for the submitted q+r+h hybrids, the time at 7 and 10 documents/s (RESULTS AF), per 1,000 topics (the "
              "test size is not public; dev documents per topic, an upper bound), and the dev hybrid recall at that depth.", "",
              "| task | pool | dev docs | per topic | dev hours (10–7/s) | hours per 1,000 topics (10–7/s) | hybrid recall (dev) |",
              "| --- | ---: | ---: | ---: | --- | --- | ---: |"]
        for c, x in d4["conditions"].items():
            for p_ in d4["pools"]:
                y = x[f"pool{p_}"]
                L.append(f"| {c} | {p_} | {y['dev_distinct_docs']:,} | {y['docs_per_topic']} | {y['dev_hours_at_10']}–"
                         f"{y['dev_hours_at_7']} | {y['per_1000_topics_hours_at_10']}–{y['per_1000_topics_hours_at_7']} | "
                         f"{f4(y['dev_recall'])} |")
        s3 = d4["submitted_three_dev"]
        L += ["", "Submitted sub-tasks together (1a + 1b + 2a history), dev size, cold cache: " + "; ".join(
            f"pool {p_}: {s3[str(p_)]['docs']:,} docs, {s3[str(p_)]['hours_at_10']}–{s3[str(p_)]['hours_at_7']} h"
            for p_ in d4["pools"]) + ".", ""]
    return L
