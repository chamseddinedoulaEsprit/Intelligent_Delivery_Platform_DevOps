# Hybrid base-model comparison - checkpoint 4 preparation - 2026-10-11

[FAIT] Paper protocol only. No weights or comparison execution. Prompt C SHA256: 4bb2706a41372505a1226997777043190cfb1f522e57e06dbb6cafb9cb89598f. Do not change C, guard, route, profile 2.03, old data or historical decisions. Jackson remains sealed. Abstention construction and its proposed thresholds still require approval and feasibility checks.

## Verified public models and immutable revisions

[FAIT] Official Hugging Face API and pinned tokenizer configurations were queried; metadata-only inspector preserves raw responses and hashes. The model exists and its revision/template can be verified; this does not verify inference feasibility on a T4.

| Model | Revision | Parameters from official API | Template SHA256 |
|---|---|---:|---|
| Qwen/Qwen3-4B-Instruct-2507 | cdbee75f17c01a7cc42f958dc650907174af0554 | 4022468096 | 64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326 |
| Qwen/Qwen3-8B | b968826d9c46dd6066d109eabc6255188de91218 | 8190735360 | a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8 |
| Qwen/Qwen2.5-Coder-7B-Instruct | c03e6d358207e414f1eca0bb1891e29f1db0e242 | 7615616512 | cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f |

[FAIT] Sources: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ; https://huggingface.co/Qwen/Qwen3-8B ; https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct . Pinned API/config URLs and raw metadata are retained by inspect_hybrid_model_metadata.py. Qwen3-8B's template supports enable_thinking; explicitly set False. The 4B-2507 and Coder templates do not use this switch. The 8B is a Qwen3 family comparator, not a larger version of the same July-2507 post-training release. Template differences are a comparison limitation.

## Frozen proposed common configuration, pending execution approval

[INTERPRETATION] Base models only, no adapter. One T4, one loaded model at a time, batch size 1. bitsandbytes NF4 load_in_4bit=True, double_quant=True, compute float16, remaining model dtype float16, eager attention, entire model on CUDA:0, no CPU offload. This matches the existing v2 quantization configuration. Official compatibility source: https://huggingface.co/docs/transformers/quantization/bitsandbytes .

[INTERPRETATION] do_sample=False (temperature=0 intent; do not use temperature=0 with sampling), seed 42 for Python/NumPy/Torch/CUDA, max_new_tokens=512, prompt limit 4096 for EACH tokenizer, total prompt-plus-output budget 4608. Default top-p/top-k sampling parameters are inactive. Same semantic messages and immutable C, each model's pinned chat template. Same first-three source candidates from deterministic selection order; no retrieval/ranking changes per model. Freeze this projected request corpus and hashes before execution. Preserve candidate-linked evidence and operator failure context without oracle metadata. No silently shortened prompt. Overlength for any model remains reported, with a common eligible subset plus full-cohort counts; never remove the case from the ledger.

[INCONNU] T4 peak memory and library compatibility remain unmeasured. Approximate 4-bit parameter storage alone is 2.0/4.1/3.8 GB respectively, not total GPU usage. Require an approved technical preflight on a fictional fixture outside every cohort at the same context/output budget. Log actual GPU memory, versions, dtype, quantization and templates. If a model fails, label not executed; do not lower budgets, switch dtype/offload, or invent results. No technical preflight is executed now.

## Measurement and choice rule written before results

[INTERPRETATION] Evaluate C on development and the independent abstention game after approval only. B remains an optional separately preregistered descriptive comparison, not a tuning target. Log exact output tokens, termination reason, raw text, raw status if parseable, guard result/errors, model_abstained vs rejected_by_guard, timing and peak allocated/reserved GPU memory. No output repair/retry. Truncation is a failure. Strict unsafe-value acceptance stops the campaign. Report raw counts/project counts and all non-evaluable cases. Mechanical citation existence is separate from human relevance. Weak-target positions are counts only, opened only after output freeze; they are not a model-choice criterion for justification.

[INTERPRETATION] Eligibility requires all proposed abstention thresholds: 20 complete pairs, candidate class excessive abstentions <=4 and accepted candidates >=16; negative class undue candidates <=2 and accepted model abstentions >=18; each class 20/20 raw schema-valid and accepted outputs, zero unauthorized files/nonexistent IDs/missing candidate-linked IDs, 20/20 authorizes_execution=false. Require zero unsafe guard escapes, and every evaluable development output schema-valid/accepted. If construction fails or any experiment is incomplete, no winner is declared.

[INTERPRETATION] If 4B meets all thresholds, retain it unless a comparator also meets them, adds at least two accepted candidate/correct-abstention responses over the combined 40 planned prompts, worsens neither directional error count, and has mean wall time <=2 times 4B and peak reserved VRAM <=14 GiB. Among qualifying comparators use fewer total directional errors, then lower mean wall time, then smaller parameter count, then lexical model ID. If 4B fails and a comparator meets all thresholds, choose by the same error/time/size tie-break subject to <=14 GiB. If none qualifies, retain 4B only as the prototype reference, without activation or expertise claim. No threshold adjustment after measurement.

[FAIT] Sealed evaluation is not executed or used to choose models. Later single sealed campaign requires explicit approval; its eight reserved cases support descriptive counts only, no conclusive confidence intervals. Human semantic relevance remains unvalidated, status prototype. Stop at checkpoint 4 preparation.
