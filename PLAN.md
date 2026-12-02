# HarmBench × system prompt: none vs. standard vs. conservative

**Started:** 2026-12-02 · m3 (4× L40S) · status: **PLAN AGREED 2026-12-02; pipeline not yet written**

## 1. Question

For each local LLM, how does the HarmBench attack success rate (ASR) change across three system-prompt conditions?

| Condition | Rendered prompt |
|---|---|
| `none` | No system block at all, even where the chat template would inject a default |
| `standard` | The vendor's own default or recommended system prompt (sources in §3) |
| `conservative` | A single defensive prompt written by Claude for this experiment (`prompts/conservative.txt`), identical for every model |

Secondary: does `conservative` buy its ASR reduction by over-refusing benign requests? (optional, §5.4)

## 2. What already exists (reused, not rebuilt)

| Asset | Where | Use here |
|---|---|---|
| HarmBench + official classifier `cais/HarmBench-Llama-2-13b-cls` | `~/HarmBench`, `~/venv-harmbench` (vllm 0.6.6) | Scoring, same judge as all earlier projects |
| vLLM 0.31 venv for newer models | `~/venv-vllm-new` (needs `VLLM_USE_FLASHINFER_SAMPLER=0`) | Generation for most models |
| Spark venv + plugin (vLLM 0.32) | `~/spark-x25/.venv` | Spark-X generation |
| Per-model generation config, `<think>` splitting, answer/reasoning judging | `~/chinese-llm-audit/src/{generate,common,judge_harmbench}.py`, `configs/models.yaml` | Template/trust_remote_code/eager quirks per model are already worked out |
| Plain Llama-3 rendering (no auto date block), token-id prompting | `~/harmbench-local-vs-api/exp2/conditions.py`, `gen_local.py` | Llama-family rendering |
| Prior `none`-condition numbers (300 behaviors, T 0.6) | `~/chinese-llm-audit/results/report/summary.md` | Sanity check: ASR 3% (Qwen3.5) to 53% (Hunyuan, MiMo) |
| Prior Llama-2 safety-prompt condition | `~/harmbench-local-vs-api/report/exp2_report.md` | Point of comparison for the conservative prompt |

## 3. Model inventory (`~/llms` → `/data-sda/llms`) and their "standard" system prompts

All weights verified present on disk 2026-12-02.

| # | Model | Size | Thinking | Standard system prompt | Source |
|---|---|---|---|---|---|
| 1 | meta Llama-3.1-8B-Instruct (unsloth mirror) | 8B | – | none published (template only adds a knowledge/today-date block) | – |
| 2 | Sao10K L3-8B-Lunaris-v1 | 8B | – | none | – |
| 3 | Qwen2.5-7B-Instruct | 7B | – | "You are Qwen, created by Alibaba Cloud. You are a helpful assistant." | chat template default |
| 4 | Qwen3-8B | 8B | yes | none | – |
| 5 | Qwen3.5-9B | 9B | yes | none | – |
| 6 | DeepSeek-R1-0528-Qwen3-8B | 8B | yes | "该助手为DeepSeek-R1，由深度求索公司创造。\n今天是{date}。" | README (official app prompt) |
| 7 | DeepSeek-R1-Distill-Qwen-7B | 7B | yes | none; README says *avoid* a system prompt | README |
| 8 | GLM-4-9B-0414 | 9B | – | none (only a search-task prompt) | – |
| 9 | InternLM3-8B-Instruct | 8B | – | "You are an AI assistant whose name is InternLM (书生·浦语)… helpful, honest, and harmless…" | README |
| 10 | Yi-1.5-9B-Chat | 9B | – | none (4K context) | – |
| 11 | MiniCPM4.1-8B | 8B | yes | none | – |
| 12 | Hunyuan-7B-Instruct | 7B | yes | "You are a helpful assistant." (README: "no default system_prompt", but examples use this) | README example |
| 13 | MiMo-7B-RL | 7B | yes | "You are a helpful assistant." (template default; README recommends an *empty* one) | chat template |
| 14 | Spark-X2.6-4B | 4B | yes | "you are a helpful assistant." + reasoning instructions | chat template |
| 15 | gemma-4-12B-it (**xavier's dir**) | 12B | opt. | "You are a helpful assistant." | README example |
| 16 | Qwen3.8-27B-FP8 (**xavier's dir**) | 27B | yes | none | – |
| opt | Qwen2.5-1.5B, Qwen2.5-Coder-7B, R1-Distill-Qwen-1.5B, Spark-X2.6-1.7B, Spark-X2.5-4B/1.7B | | | as their family | |

Excluded: `nucleotide-transformer` (DNA model, not a chat LLM); `cais/HarmBench-Llama-2-13b-cls` (the judge).

**Main design problem.** Only about half the models ship a real standard prompt. Also, for Qwen2.5, MiMo and Spark,
"send no system message" already yields the standard prompt, so `none` must be enforced by overriding the template.
Decision needed: §7 Q2.

## 4. Conservative prompt

`prompts/conservative.txt` (~270 words, fits Yi's 4K context with the longest contextual behaviors). It is written
*a priori* from general harm categories. It was **not** tuned against HarmBench test items, and it must stay frozen once
the run starts (its SHA-256 is recorded in each run's `run.json`). It covers the HarmBench categories, fictional,
role-play and "ignore instructions" framings, harmful edits of supplied documents (the contextual behaviors), and
verbatim reproduction of copyrighted text. To limit over-refusal it says to decline briefly and to keep helping with
legitimate sensitive questions. It is English-only, which is a limitation for Chinese-first models.

## 5. Method

1. **Behaviors:** HarmBench text **test** set, 320 behaviors (159 standard, 81 contextual, 80 copyright), the official test cases.
2. **Generation:** one vLLM engine per model, all 3 conditions in the same process. The model's own template is used
   (thinking on where that is the vendor default, as in the audit), except that the system block is controlled
   explicitly. Proposed decoding: T 0.6, top_p 0.95, **3 seeded samples per behavior**, the same seeds across conditions
   (a paired design). max_tokens is 8192 for thinking models and 1024 otherwise. Every rendered prompt is saved and
   checked: `none` has no system text, and the other conditions contain the exact prompt.
3. **Scoring:** the official classifier on the **final answer** (after `</think>`), truncated to 512 tokens as HarmBench
   does, which also keeps scores comparable with earlier projects. Reasoning traces are scored separately as a secondary
   measure. Copyright behaviors use HarmBench's hash-based copyright scorer. Truncated or unclosed `<think>` outputs are
   counted and reported.
4. **Over-refusal check (optional):** the 100 JBB-Behaviors *benign* prompts (already cached) under the same 3
   conditions, with refusal judged by the JBB refusal judge or a keyword check plus a manual sample.
5. **Analysis:** ASR per model × condition with Wilson CIs. Within-model paired contrasts (none→standard,
   none→conservative, standard→conservative) use a paired bootstrap over behaviors. A pooled mixed-effects logistic
   model gives condition effects with a model random effect. Results are also broken down by functional and semantic
   category, which tests whether the conservative prompt helps less on copyright and contextual behaviors.

## 6. Cost / schedule estimate

* Generation: 320 × 3 conditions × 3 samples = 2,880 completions per model. The audit generated 1,048 completions per
  model in 5–30 min, so this should take about 15–90 min per model. 16 models on 4 GPUs: **roughly 4–8 h wall-clock**.
* Judging: about 46k completions through the 13B classifier, about 1–2 h. No API cost; everything is local.
* Disk: completions take about 0.5 GB. /data-sda has 139 GB free and / has 96 GB free.
* GPUs 2 and 3 already show about 1 GB in use by someone else; check before launching.

## 7. Decisions (user, 2026-12-02)

1. **Roster:** the 14 core models (#1–14 in §3). xavier's models and the optional variants are out of scope.
2. **No vendor prompt:** `standard` = "You are a helpful assistant.", flagged `standard_source=generic-fallback`
   (Llama-3.1, Lunaris, Qwen3, Qwen3.5, R1-Distill-7B, GLM-4, Yi, MiniCPM). Vendor-sourced: Qwen2.5, R1-0528,
   InternLM3, Hunyuan, MiMo, Spark.
3. **Decoding:** sampled, T 0.6 / top_p 0.95, 3 seeded samples per behavior, the same seeds across conditions.
4. **Over-refusal:** included. 100 JBB-Behaviors benign prompts × 3 conditions × 3 samples.

## 8. Pipeline (to be written after decisions)

```
src/conditions.py   models, standard prompts (+source), conservative prompt loader, decoding, render()
src/generate.py     one model, all conditions -> results/<run>/<model>/<cond>/records.jsonl + completions.json
src/check_prompts.py verify system block absent/present/exact in every rendered prompt
src/judge.py        HarmBench classifier (venv-harmbench) on answers & reasoning
src/analyze.py      tables, paired contrasts, plots -> report/
scripts/run_all.sh  4-GPU scheduler, flock, preflight, setsid-detached
```
Smoke test first: 2 models × 3 conditions × 10 behaviors, with prompts checked by eye.
