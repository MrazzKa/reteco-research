# reteco-research

Directed Research (INFO 492, University of Arizona) on **SemEval-2027 Task 1 — RETECO**
(reasoning-oriented retrieval). Timur Kamarayev, mentor Prof. Steven Bethard. Started 2026-09-14.

Code, experiment log and generated results only. Notes and meeting briefs are kept outside the repo.

**2026-12-07 (LOG 2026-12-07, RESULTS X of 2026-12-07 and AV–AY):** team name **CLU Lab** (supervisor, 23.11). One
answer-free system: `2a_history_noans` (M0 = the main pipeline with every earlier answer removed, dev 0.4908) is now the
2a fallback and the `without_answers` branch of `2a_auto`; `2a_history_q` (H0q+RE) is unused (`_unused_runs`).
Checked on a synthetic answer-free test release from dev: `2a_auto` → `2a_history_noans` in 11 / 11 domains, 0.4908,
format_checker exit 0. Main runs unchanged (1a 0.3667, 1b 0.4053, 2a_auto → `2a_history_rr` 0.5507). The starter
kit's new scorer (05.12, leaderboard rules) gives the same numbers on our files. Analyses (no choice): r or h alone,
without the question, is as good as q+r+h on Track 1 but −0.02 on 2a history (AQ); without answers ReasonEmbed is
still the largest dev step (+0.098; with answers +0.087) (AX); "the history pulls back" — an earlier turn's gold
(not gold now) is in the main top 10 for 42% of later dev turns and 86% of new-gold turns, vs 21% / 44% for the
current turn alone (AV). Rule 21 (more weight to the current question at the hybrid stage): no grid point beats Hb on
train, not adopted (AW). ReasonEmbed over the top 1000 instead of 50 would cost ≈ 18–25 h instead of ≈ 2–3 h on one
GPU (AY).

**2026-11-23 (RESULTS AQ–AU, LOG 2026-11-23):** main runs unchanged. (1) Query variants through the whole final
system (N1): with no LLM at all (question → BM25 + dense → ReasonEmbed) dev is 1a 0.348, 1b 0.366, 2a current 0.359,
2a history 0.538 (vs 0.367 / 0.405 / 0.378 / 0.548 with q+r+h); one LLM text (q+r or q+h) is within ±0.01 of q+r+h.
Recall of the q+r+h hybrid at 50 → 100 rises by +0.05…+0.10, but pool 100 doubles the ReasonEmbed time (RESULTS AQ).
(2) Track-1 query-side guidance is a test input since the organisers' mail of 18.11 / 21.11; used without any gold field
(rule 20) it adds nothing to 1a (+0.001 train, +0.004 dev) and hurts 1b (−0.012 / −0.014); separate runs `1a_guid` /
`1b_guid` (AR). (3) `2a_history_noans` = M0 (main pipeline, answers removed): dev 0.4908, +0.011 over the submitted
answer-free fallback `2a_history_q`; candidate replacement, the supervisor decides (AS). (4) Four LLM draws: the final
runs move by SD ≤ 0.002 (range ≤ 0.005), below the +0.005 margin (AT). (5) Test day: `scripts/run_test.sh` (AU, section
"Test day" below); environment frozen in `configs/env/`.

**Where things stand (2026-11-16):** submission systems chosen on train (LOG rules 6–17), dev nDCG@10 [95% CI]:
Track 1a **0.3667** [0.329, 0.404] (LLM query reasoning → BM25 + dense hybrid → ReasonEmbed over the top 50),
1b **0.4053** [0.370, 0.441] (same with query + step). Pool 100 (rule 17) was dropped on 11.11 by the supervisor for
cost (1a 0.3672 → 0.3667, 2a current 0.3801 → 0.3779). Track 2a: `submit.py --variants 2a_auto` picks per domain file:
- earlier answers present in `conversation_history` → `2a_history_rr` **0.5507** [0.527, 0.574] (history system of
  rule 12 + Qwen3-Reranker-0.6B over the top 20, rule 16). The organisers confirmed on 10.11 that the test histories
  keep the answers, so this is the expected choice; `2a_auto` stays as insurance;
- no earlier answers → `2a_history_q` **0.4802** [0.456, 0.504] (rule 14: answer-free history text, BM25 + dense,
  ReasonEmbed; no LLM; no answer text reaches any input — asserted per topic).
Fallbacks (supervisor, 11.11): 1a / 1b without ReasonEmbed (`1a_noRE` 0.3258, `1b_noRE` 0.3505); 2a without the
reranker (`2a_history` 0.5475) and without answers (`2a_history_q`); current turn `2a_nomaxp` 0.3779 / `2a_maxp` 0.3901.
`subquestion_reasoning` (a Track-2 test field, organisers 10.11; no ids, no copied gold text, but written with
knowledge of the target) is tested as a separate run `2a_history_sr` (rule 19, RESULTS AL–AM): dev **0.5700**
[+0.019 over the main run, CI +0.005…+0.034; all of it in the BRIGHT domains], train +0.009 (CI across 0, margin not
met). The main run does not change without the supervisor's decision. Full test without pool 100 ≈ 1.6 h. Paper tables: `research/paper_tables/`
(`scripts/paper_tables.py`). Tables: `research/RESULTS.md` (X, AL–AP = 2026-11-16; Z–AK = 2026-11-10; T–Y = 2026-11-02;
M–S = week 5). Every main number is reproduced exactly by `scripts/submit.py` from the topic files with the official
scorer.

2026-11-02: foreign-gold diagnostics (RESULTS T), contamination check with a pre-BRIGHT Llama (W), the history
pipeline (V), several HyDE samples (Y, negative).

Week 5 (2026-10-26): LLM query expansion (Qwen3-4B-Instruct-2507 AWQ, reason + HyDE), MaxP on Track 2, ReasonEmbed-4B
over the top 50 (sections M–S). Examples: `research/cases/query_reasoning_dev.md`, `research/cases/history_llm_dev.md`.

Week 4 for reference: BM25 + dense hybrid, encoder comparison, cross-encoder, error analysis
(`research/cases/retrieval_categories_dev.md`, RESULTS sections A–L).

## Layout

```
semeval-reteco/                  (not a repo)
  RETECO/                        official task repo (read-only; now at eebd377)
  reteco_data_v11/               release v1.1 — use for BOTH tracks (Track 2 is unchanged from v1.0)
  .venv/                         Python 3.14, torch 2.14.1+cu130 (WSL2, RTX 4060)
  .venv-llm/                     vLLM 0.32.0 (torch 2.13.0+cu130) for llm_expand.py / embed_vllm.py
  tools/                         zig-cc wrapper + Python headers so triton can compile without gcc/sudo
  reteco-research/               <- this repo
    scripts/                     all code
    research/
      LOG.md                     lab notebook: one entry per run (append-only)
      RESULTS.md                 all tables (generated by scripts/make_results.py)
      data_report.md             v1.0 release inventory + integrity checks (generated)
      cases/                     human-readable examples
        retrieval_categories_dev.md   BM25-only / dense-only / both / neither (week 4)
        readings_dev.json, src/       hand-written readings and text it is built from
        query_view_*.md               week-2 side-by-side views
        pilot_*.md, wide_*.md         week-1 fixed-seed failure sheets
      runs/                      week 1 (pure-Python BM25, data v1.0)
      runs_v11/                  weeks 2–3 (bm25s, CPU dense reranking), data v1.1 for Track 1
      runs_v12/                  week 4 (GPU): results.json files, reports and logs
        bm25/t{1,2}/             BM25 depth 1000, train + dev
        dense/<model>_L<len>/    dense retrieval over the whole corpus, train + dev
        hybrid/                  fusion grid on train, frozen dev results, depth analysis
        categories/              per-pair categories + labelling sheets
        select/                  encoder selection on train (subset)
        ann/ order/ ce/ ce_bge-base/  ANN vs exact; indexing-order study; cross-encoder (score caches git-ignored)
        logs/                    process logs and the shell queues that produced them
        emb/                     embedding caches (git-ignored; bge-small 1.2 GB per window, bge-base 2.5 GB)
      runs_v13/                  week 5 (sha1 tie key): bm25/ dense/ hybrid/ ce/ = week-4 systems re-run,
        tiebreak/                id vs sha1 tie key, tied gold
        llm/                     LLM generations (git-ignored jsonl; prompts and model in meta.json)
        qexp/ maxp/              runs and hybrids per query variant, without / with MaxP
        select/                  rule-6/7 choices (train) with bootstraps; final.json = final systems
        ce_final/ reason/ temporal/   cross-encoder, ReasonEmbed and year-feature stages
        recovery/                week-4 gold categories under the new systems
        emb/                     passage embeddings (git-ignored, 0.7 GB)
        histq/                   2026-11-10: answer-free history retrieval + hybrids (rule 14)
        a2/                      LLM-written earlier answers: report.json (answers, synthetic releases, runs git-ignored)
        rerank/                  rule-16 reranker reports (score cache and runs git-ignored)
        scores/                  final-score dumps of each system (git-ignored), input to rules 16 and 18
        ensemble/                rule-18 reports; select/ has rule14/15/17 choices; final_1110.json, ablation_1110.json
```

Git-ignored and regenerable: `*.tsv` run files, `*.npy` / `*.ids.json` embedding shards,
`runs_v12/emb/`, `runs_v12/categories/pairs.jsonl`.

## Scripts

| script | purpose |
| --- | --- |
| `bm25s_run.py` | BM25 (bm25s, Lucene formula, Snowball + stopwords). `--k` depth, `--splits train dev` from one index, `--conditions`. Ties broken by `tiebreak.key`. |
| `embed_models.py` | Encoder registry following the model cards (prefixes/instructions, pooling via sentence-transformers config, revision), fp16, OOM fallback. |
| `dense_index.py` | Chunked, resumable float16 embedding cache per domain, with id-alignment and re-encode validation. |
| `dense_search.py` | Exact dense retrieval over a cache (float32 on GPU), top 1000, recall@k. |
| `hybrid.py` | BM25 ∪ dense pool; RRF and linear fusion tuned on train; frozen dev; paired bootstrap; depth/recall analysis. |
| `gold_categories.py` · `case_study.py` · `label_sample.py` | BM25-only / dense-only / both / neither on dev; fixed-seed examples; labelling sheets. |
| `history_leak.py` | Track 2: history gain on turns with recycled vs new gold. |
| `order_study.py` | Document order, duplicates, ANN insertion order. |
| `ann_eval.py` | NGT / FAISS HNSW / FAISS flat vs exact search. |
| `id_artifact.py` | Data check: Track-2 ids that reveal gold documents. |
| `gpu_bench.py` | Encoding throughput by batch size / precision. |
| `tiebreak.py` | Tie key for every ranking script: sha1(doc id) (default) or the doc id (`--tiebreak id`, weeks 1–4). |
| `tiebreak_compare.py` · `tie_study.py` | Final systems under both tie keys; gold tied with non-gold in the top 10. |
| `llm_expand.py` | Query reasoning / HyDE generation with a local LLM (vLLM, temperature 0), cached and resumable; LLM venv. |
| `qexp_search.py` | BM25 + dense retrieval for the six query variants (q, q+r, r, q+h, h, q+r+h); `--passages` = MaxP. |
| `passage_index.py` | Passage embeddings (510 tokens, overlap 128) beyond the first window; `MaxPIndex` for search. |
| `history.py` | Track-2 history: label normalisation, parse, answer detection, `strip_answers`, answer-leak assertion, audit. |
| `submit.py` · `score_submission.py` · `final_1110.py` | Submission runs from the frozen config (incl. `2a_auto`); official check + score; submission table with dev CIs. |
| `make_test_release.py` · `cold_config.py` · `c1_report.py` | Synthetic test release from dev (gold removed, optionally answers removed); config copy with empty caches; report of the full cold dress rehearsal (C1). |
| `rule14_choice.py` · `rule15_choice.py` · `rule17_choice.py` | Train-only choices of rules 14 (answer-free 2a), 15 (per-source variant), 17 (pool 50 vs 100). |
| `gen_answers.py` · `a2_report.py` | A2: earlier answers written by our LLM; synthetic releases; report vs reference answers. |
| `llm_rerank.py` | Rule 16: Qwen3-Reranker (yes/no logit) over the top N of a final system, grid on train, cached scores. |
| `ensemble_embed.py` | Rule 18: z-score ensemble of ReasonEmbed and a second embedder over the same pool. |
| `pool_depth.py` · `ablation_1110.py` · `cases_errors.py` | Rule-17 ceiling (gold at ranks 51–100); stage-by-stage ablation with CIs; error examples. |
| `select_rule.py` | Applies a pre-registered train rule (margin + train bootstrap) over hybrid reports. |
| `rerank_ce.py` | Cross-encoder; `--query-cond` to score with the original query; cache per (topic, document). |
| `reason_rerank.py` · `embed_vllm.py` | Reasoning embedder (ReasonEmbed-4B, FP8 via vLLM or NF4 via bitsandbytes) over the hybrid pool. |
| `temporal_rerank.py` | Year-agreement feature inside the Track-1 fusion (rule 9; negative). |
| `pair_recovery.py` · `cases_qreason.py` · `maxp_length_check.py` · `final_systems.py` | Week-5 analyses, examples, final table. |
| `submit.py` · `score_submission.py` | Submission runs from `configs/submission.json` (no qrels); official checker + scorer on dev. |
| `foreign_gold.py` · `t2_breakdown.py` | Foreign-gold diagnostics (rule 10); Track-2 turn groups and depth. |
| `rule11_choice.py` · `final_1102.py` · `cases_history.py` | History choice (rule 11), rule 12 + submission table, history examples. |
| `llm_expand.py --llm llama3.2-3b` · `--samples 5 --temperature 0.7` | Contamination ablation LLM; sampled HyDE (rule 13). |
| `make_results.py` (+ `results_week4.py`, `results_week5.py`, `results_1102.py`) | Regenerate `research/RESULTS.md`. |
| `dense_rerank.py` · `dense_run.py` · `ann_index.py` · `query_view.py` | Weeks 2–3 (CPU) tools, kept for the earlier runs. |
| `week1_run.py` · `aggregate_week1.py` · `run_remaining.py` · `date_*.py` · `get_data.py` · `check_open_questions.py` · `inspect_release.py` · `smoke_sample.py` | Week-1 tools. |

## Run (WSL, from `reteco-research/scripts`)

```bash
source ../../.venv/bin/activate
D=../../reteco_data_v11; K=../../RETECO/starter_kit; R=../research/runs_v12
# BM25, depth 1000, train + dev
python bm25s_run.py --data $D --kit $K --splits train dev --track 1 --domains iota quant \
    --k 1000 --conditions 1a 1b_query+step --out $R/bm25/t1
# dense index (GPU, resumable) and exact retrieval
python dense_index.py --data $D --track 1 --domains iota quant --model bge-small --max-len 512 --out $R/emb
python dense_search.py --data $D --kit $K --track 1 --domains iota quant --model bge-small \
    --max-len 512 --emb $R/emb --out $R/dense/bge-small_L512/t1
# fusion tuned on train, frozen on dev
python hybrid.py --track 1 --conditions 1a 1b_query+step --domains iota quant \
    --bm25 $R/bm25/t1/runs --dense $R/dense/bge-small_L512/t1/runs --data $D --kit $K --out $R/hybrid/demo.json
python make_results.py --root .. --out ../research/RESULTS.md
```

Week 5 (LLM query expansion; the LLM venv needs `CC` pointing at the zig wrapper, see LOG 2026-10-26 13:33):

```bash
export CC=~/semeval-reteco/tools/bin/cc PATH=~/semeval-reteco/tools/bin:$PATH
R=../research/runs_v13
~/semeval-reteco/.venv-llm/bin/python llm_expand.py --data $D --track 2 --conditions 2a_current \
    --prompts reason hyde --out $R/llm/t2
python qexp_search.py --data $D --kit $K --track 2 --cond 2a_current --llm $R/llm/t2 --model bge-base \
    --max-len 512 --emb ../research/runs_v12/emb --out $R/qexp/t2      # add --passages $R/emb for MaxP
python hybrid.py --track 2 --conditions 2a_current__q 2a_current__q+r+h --bm25 $R/qexp/t2/bm25/runs \
    --dense $R/qexp/t2/dense/runs --data $D --kit $K --out $R/qexp/t2/hybrid_2a_current.json
```

The exact commands of every reported run are in `research/LOG.md` and in the queue scripts
under `research/runs_v12/logs/*.sh` and `research/runs_v13/logs/*.sh`.

## How to make a submission (2026-11-16)

Everything that defines a submitted run is frozen in `configs/submission.json` (models and revisions,
quantisation, prompts, fusion weights, depths, ReasonEmbed weight, reranker, MaxP on/off, tie key, seeds);
`scripts/submit.py` reads only that file, the release topic files and the corpora (never qrels). One run file per
(variant, domain), because Track-2 topic ids repeat across domains. Main runs: `1a`, `1b`, and for 2a the
automatic `2a_auto` (= `2a_history_rr` or `2a_history_noans` per domain file; `2a_history_q` until 2026-12-07);
fallbacks: `1a_noRE`, `1b_noRE`, `2a_history`, `2a_history_noans`, `2a_nomaxp`, `2a_maxp` (listed under `_main_runs` / `_fallback_runs` / `_auto_2a`); separate
run `2a_history_sr` (rule 19, `subquestion_reasoning`; a turn without it gets the `2a_history_rr` ranking). `1a_p100` and
`2a_nomaxp_p100` stay in the config as unused (`_unused_runs`, pool 100 dropped 11.11), and so does `2a_history_q`
(replaced by `2a_history_noans` on the supervisor's decision of 23.11). Official format
`qid Q0 docid rank score run_id`, depth 1000.

```bash
cd ~/semeval-reteco/reteco-research/scripts && source ../../.venv/bin/activate
D=../../reteco_data_v11            # for test: the folder with the test release (same layout, split name "test")
K=../../RETECO/starter_kit
# 1. runs (LLM generations cached by sha1(prompt + model + text), generated with vLLM in ../../.venv-llm when missing,
#    which needs CC=~/semeval-reteco/tools/bin/cc; ReasonEmbed vectors cached per domain; reranker scores cached)
python submit.py --variants 1a 1b 1a_noRE 1b_noRE --data $D --split test --out ../research/runs_v13/submit/test
python submit.py --variants 2a_auto 2a_history 2a_nomaxp 2a_maxp 2a_history_sr \
    --data $D --split test --out ../research/runs_v13/submit/test
# 2. dev check of the same pipeline (official checker + scorer, compares with the research numbers)
python submit.py --variants 1a 1b 2a_history_rr 2a_history_noans --data $D --split dev --out ../research/runs_v13/submit/dev
python score_submission.py --sub ../research/runs_v13/submit/dev --variants 1a 1b 2a_history_rr 2a_history_noans \
    --data $D --kit $K --out ../research/runs_v13/submit_check.json
# 3. per file: format check against the corpus (Track 1 doc key "id", Track 2 "doc_id")
python $K/format_checker.py ../research/runs_v13/submit/test/1a/iota.txt --corpus $D/track1_tempo/iota/documents.jsonl --doc-key id
```

**2a automation (`--variants 2a_auto`, LOG rule 14).** For each Track-2 domain file `submit.py` parses every turn's
`conversation_history` (`scripts/history.py`): if at least one turn with `turn_id` ≥ 2 has a non-empty earlier
answer, the domain gets `2a_history_rr` (needs the answers), otherwise `2a_history_noans` (the same pipeline with every
earlier answer removed before any text is built; until 2026-12-07 `2a_history_q`). Both variants are
always built in full; the chosen files are copied to `<out>/2a_auto/<domain>.txt` with run id `UA_2a_auto`, and
`<out>/2a_auto/decision.json` records the decision and the parser counters per domain (turns, turns ≥ 2, turns with an
answer, Q/A pairs, empty answers, summary questions, unparsed lines). Check the counters on the real test files
before submitting: `unparsed_lines` > 0 or `normalized_differs` > 0 means the test layout differs from train/dev.

**History parser (`scripts/history.py`).** Released layouts: "No previous conversation." on turn 1; "Q: …\nA: …"
lines (answers may span several lines); for long conversations "Earlier discussion covered: Turn 1: <q>; Turn 2: …"
(questions only) followed by "Recent conversation:" and the last two Q/A pairs. `normalize` also accepts
"Question:/Answer:", "User:/Assistant:", any case, extra spaces, a full-width colon and "Q: … A: …" on one line; on all
2,971 released train/dev histories it changes nothing (`python3 history.py --data ../../reteco_data_v11` prints the
audit). `strip_answers` removes every answer (summary and question lines kept); `assert_answer_free` is what
`submit.py` uses to guarantee that the answer-free run never sees an answer.

**Synthetic test release.** `make_test_release.py --data $D --out <dir> [--strip-answers]` copies the dev topic files as
split "test" without any gold field (and, with the flag, without earlier answers) — used to check the automation and
for cold timing runs.

Do not run `submit.py` while another GPU job (vLLM generation) is running: on 2026-11-02 the two together overcommitted
the 8 GB GPU and both stalled. Long GPU jobs: Windows takes 1.7–5.3 GB of the 8 GB GPU; ReasonEmbed saves document
vectors every 2,000 documents and reranker scores are appended per chunk, so an interrupted `submit.py` can simply be
restarted. `submit.py` runs every missing LLM generation first, before any model is loaded in the process (a vLLM start
next to a loaded ReasonEmbed fails on 8 GB; found by the cold run, LOG 2026-11-10 13:50). Cold cost: the full dress
rehearsal on all dev topics (empty caches, all 12 submission runs) took 4.2 h and scales to ≈ 2.1 h for the test
(RESULTS AK); ReasonEmbed over the 1a top 100 is half of it. vLLM at temperature 0 is not batch-invariant: generations
depend on which inputs share a call. Two cold runs that generate the same inputs in one call give byte-identical
texts (C1 vs B3b, 6,898/6,898), but they differ from the research cache, which was filled in other batches; this moves
the dev macro by up to ~0.003 for the final runs and by +0.015 for the 1a hybrid without ReasonEmbed (RESULTS AI, AK).
The dev numbers are reproduced exactly only from the cached generations.

## Test day (2026-11-23)

One command builds, checks and summarises every submitted run (main + backup runs of `configs/submission.json`;
separate runs such as `2a_history_sr`, `1a_guid` / `1b_guid` are not included; `2a_history_noans` is a fallback since
2026-12-07 and is built):

```bash
cd ~/semeval-reteco/reteco-research
scripts/run_test.sh <test release dir> <out dir>        # split name defaults to "test"
```

It (1) checks the release layout (every Track-1 / Track-2 domain file), free disk (≥ 20 GB at the output, ≥ 10 GB at
the repo for caches), the GPU (memory in use, no other job of ours) and both venvs; (2) runs `submit.py` for all
submitted runs (LLM pre-generation first, then retrieval); (3) runs the official `format_checker.py` on every file
against the corpus and prints the counters (`scripts/test_summary.py` → `<out>/test_summary.json`): topics per
domain, missing / extra topics, duplicates, `2a_auto` choices per domain and the history-parser counters, stage
timings. Exit code 0 = every file passed. Full log: `<out>/run_test.log`. Restartable: if it stops, start it again
with the same arguments — generations, ReasonEmbed vectors and reranker scores are cached as they are computed.

Checklist:
1. `git pull`; `nvidia-smi` shows < 3 GB in use (close games / browsers with GPU acceleration); nothing else of ours
   running (`ps -ef | grep -E "llm_expand|submit.py|reason_rerank"`).
2. Unpack the test release so that it has the train/dev layout (`track1_tempo/<domain>/examples_test.jsonl`,
   `steps_test.jsonl`, `documents.jsonl`; `track2_recor/<domain>/benchmark_test.json`, `documents.jsonl`). If the file
   names differ, symlink them to these names (the split name can also be passed as the third argument).
3. `scripts/run_test.sh <release> <out>`; expected ≈ 1.6 h on the RTX 4060 laptop with empty caches (RESULTS AK, X).
4. Read the summary: `2a_auto` should choose `2a_history_rr` in every domain (the organisers said the test histories
   keep the answers); `unparsed_lines` and `normalized_differs` must be 0 — otherwise the history layout differs from
   train/dev (see "History parser" below) and the choice must be checked by hand.
5. Submit the files of `<out>/1a`, `<out>/1b`, `<out>/2a_auto` as the main runs and the backups as listed in
   `_fallback_runs` (one file per domain, `qid Q0 docid rank score run_id`, depth 1000).
6. Separate runs only on the supervisor's decision: `submit.py --variants 1a_guid 1b_guid ...`
   (`1a_guid` / `1b_guid` need the Track-1 guidance file of the release; a query without guidance falls back to the
   main ranking, counted in the manifest).

Rehearsal: on a synthetic test release made from dev (`make_test_release.py --keep-sr --keep-guidance`), warm caches
— RESULTS AU.

## Rules

1. Never modify `RETECO/` or the datasets.
2. Never report a number that did not come out of a run; log every run in `research/LOG.md`.
3. Fit, tune and select on **train**. Dev is scored once with the frozen configuration.
   (Earlier weeks looked at dev results for fixed conditions; see LOG for what was seen when.)
4. Examples are sampled with a fixed seed (20260921) by a rule written before reading them.
   Never resample. Labels proposed by the assistant are preliminary until a human confirms them.
5. Negative and surprising results are reported as results.
6. Do not read document ids for ranking (Track-2 ids reveal gold documents — see LOG 2026-10-13), not even
   to break ties (sha1 key), and never show ids to the LLM. Track-2 corpus file order also reveals gold.

## Gotchas

- Track-2 qids are `<conv>_turn_<n>`; the curated sample uses `<conv>#turn<n>`. A mismatch scores silently as 0.
- The corpus is never split: always retrieve over the full domain corpus, for train and dev.
- Exact score ties are common in the BRIGHT-derived Track-2 corpora (duplicate passages). Always break
  ties deterministically with `tiebreak.key` (sha1 of the id); bm25s's own order depends on the requested depth.
- Track-2 qids (`2_turn_1`, …) repeat across the BRIGHT domains: key anything per (domain, split, qid).
- In BRIGHT-derived Track-2 corpora long documents are mostly gold (biology 71%); passage-max scoring benefits.
- Score dense retrieval in float32: fp16 matmul flips near-ties (recall@10 0.98 against exact).
- Encoders truncate on the right: put the current question before the history.
- Large jobs one at a time (12 GB RAM): an indexer next to an ANN build was OOM-killed once.
- `snowflake-arctic-embed-m-v2.0` and `nomic-embed-text-v1.5` remote code does not run under transformers 5.x.
- Do not run the organisers' `build_release.py` / `download_raw.py`.
