# V2 decision report - code localization (2026-10-11)

## Frozen run results

[FAIT] No generation was launched for this report. It summarizes the archived Hugging Face NF4 run: Qwen/Qwen3-4B-Instruct-2507, revision cdbee75f17c01a7cc42f958dc650907174af0554, prompt B, temperature 0, seed 42, max_new_tokens=512. Input SHA256: 3dafe581e113476d971bb554236417ce4a9cf6dad0a62cefe1bebb370538235d. Generation SHA256: cd32c96f9469388f8de2ea7a344bdbde17eb37490d1db1c1a45a239ca56462f1.

[FAIT] Of 24 inputs: 24 guard-accepted; 6 candidate; 18 model_abstained; 0 rejected_by_guard; 7 non-evaluable because the weak target is absent from the pool; 17 evaluable. Rejection reasons: malformed JSON 0; schema violation 0; unauthorized file 0; unlinked citation 0. All 24 generations stopped at EOS; none reached the 512-token limit.

[FAIT] Of the 6 candidate responses, 4 are evaluable and 2 have the weak target at rank 1. Evaluable: Compress-19 (rank 1), Jsoup-85 (rank 1), Jsoup-67 (not rank 1), Time-27 (not rank 1). Non-evaluable: Compress-13 and Jsoup-46. Counts only; no percentage.

## Text grouping of abstention explanations

[FAIT] Coding rule applied in this priority order: "no file linked" if the response explicitly says no evidence directly links a candidate file; otherwise "insufficient evidence" if it mentions insufficient context/evidence, truncated/incomplete excerpts, or an unestablished causal link; otherwise "other".

[FAIT] Counts: no file linked 11/18 (Compress-22, Compress-25, Compress-16, Compress-15, Compress-10, Jsoup-17, Time-22, Time-15, Time-16, Time-25, Time-24); insufficient evidence 7/18 (Compress-37, Jsoup-91, Jsoup-84, Jsoup-53, Jsoup-43, Time-23, Time-19); other 0/18.

[FAIT] This categorization is retrospective: the explanations had already been viewed in prior work, so the taxonomy was not preregistered before any access to those texts. Do not present it as prospective annotation.

[FAIT] Lexical comparison of stack-frame filenames to candidate basenames finds 4 abstentions where the trace names a candidate: Compress-22 (BZip2CompressorInputStream.java), Compress-37 (TarArchiveInputStream.java), Jsoup-84 (W3CDom.java, NodeTraversor.java), Jsoup-53 (QueryParser.java, Selector.java, Element.java). [INTERPRETATION] This does not prove an abstention was wrong; a stack frame alone does not establish cause.

## Ranking on 17 evaluable cases

[FAIT] Rejections and abstentions count as ranking failures.

| Method | Top-1 | Top-3 | MRR |
|---|---:|---:|---:|
| Qwen base, prompt B | 2/17 (11.8%) | 4/17 (23.5%) | 0.157 |
| First shuffled candidate | 3/17 (17.6%) | 15/17 (88.2%) | 0.461 |
| Random, mean of 10,000 draws/case | 25.0% | 75.2% | 0.521 |
| Pre-shuffle selection order | 13/17 (76.5%) | 16/17 (94.1%) | 0.858 |
| BM25 | 8/17 (47.1%) | 16/17 (94.1%) | 0.672 |

[FAIT] Pre-shuffle selection order is non-independent because it shares name and package-proximity signals with pool construction. BM25 did not build the pools, but ranks the same candidates; it is reported as a non-independent baseline.

[FAIT] Paired case bootstrap, 10,000 replicates, percentile 95% CI for Qwen minus baseline:

| Baseline | Top-1 | Top-3 | MRR |
|---|---:|---:|---:|
| First shuffled | [-0.294, 0.176] | [-0.882, -0.353] | [-0.520, -0.074] |
| Random mean | [-0.251, 0.044] | [-0.694, -0.282] | [-0.502, -0.188] |
| Selection order | [-0.882, -0.412] | [-0.882, -0.471] | [-0.892, -0.495] |
| BM25 | [-0.647, 0.000] | [-0.941, -0.412] | [-0.755, -0.250] |

[FAIT] Descriptive results by project:

| Project | Evaluable N | Qwen Top-1 / Top-3 / MRR | First shuffled | Random mean | Selection order | BM25 |
|---|---:|---:|---:|---:|---:|---:|
| Compress | 7 | 14.3% / 14.3% / 0.143 | 28.6% / 100% / 0.524 | 25.0% / 75.2% / 0.521 | 85.7% / 85.7% / 0.893 | 28.6% / 100% / 0.595 |
| Jsoup | 4 | 25% / 50% / 0.333 | 0% / 75% / 0.354 | 24.8% / 75.3% / 0.520 | 50% / 100% / 0.708 | 25% / 75% / 0.479 |
| Time | 6 | 0% / 16.7% / 0.056 | 16.7% / 83.3% / 0.458 | 25.2% / 75.2% / 0.522 | 83.3% / 100% / 0.917 | 83.3% / 100% / 0.889 |

[FAIT] Case bootstrap ignores within-project correlation and may be optimistic. Project results are descriptive: 17 cases across 3 projects; no separate verdict for Time.

## Limitations and frozen decision

[FAIT] Limitations: possible Defects4J pretraining contamination; pool mostly from the same package; target absent in 7/24; excerpts capped at 128 tokens and traces at 640; v2 prompts reach 2,542 tokens, longer than the earlier prompt-B validation (1,297-1,925); Hugging Face NF4 evaluation only, with no inference for Ollama.

[FAIT] Patch-file overlap is weak supervision, not causal proof.

[FAIT] Decision under the frozen rule: **"aucune valeur de classement demontree"**.

[FAIT] Do not claim: "the model localizes well/poorly"; "worse than chance" without stating abstentions count as failures; "heuristics localize the cause"; "abstentions are errors"; interpret a rate from 6 responses; generalize to Ollama or other projects; call the model usable or expert.

[FAIT] Status: **prototype**. This report records v2 only; it does not change frozen data, prompt, model, or route.
