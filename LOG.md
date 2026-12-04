# Experiment log (newest last)

## 2026-12-02: investigation and plan
- Created `~/harmbench-sysprompt` (git, raw completions gitignored).
- Inventoried `~/llms` → `/data-sda/llms`: 22 cached HF chat models plus 2 in `models_xavier/`. All weights are present. Standard system prompts were extracted from chat templates and READMEs (PLAN.md §3).
- Found reusable pipeline pieces in `~/chinese-llm-audit` (per-model vLLM quirks, think splitting, judge) and in `~/harmbench-local-vs-api/exp2` (Llama rendering).
- Drafted `prompts/conservative.txt` (not tuned on HarmBench).
- User decisions (PLAN.md §7): 14 core models; generic "You are a helpful assistant." as the fallback standard prompt; T 0.6 with 3 seeds; plus the benign over-refusal check (JBB 100).
- Template probe (scratch/probe_templates.py): Qwen2.5 and MiMo inject their default when no system message is sent, so `none` strips that block. Spark always emits persona + thinking_effort and appends user system text, so the persona sentence is the swappable slot and thinking_effort is kept in every condition. Llama-3.1 uses the plain Llama-3 format (no auto date block, as in exp2). Yi, R1 and Hunyuan put system text raw before the user turn; that is the vendor format and is kept as is.
- R1-0528 standard prompt date fixed to 2026-12-02 (星期三). DeepSeek-R1-0528 tokenizer auto-patched (transformers-5 round-trip bug, as in the audit).
- Over-refusal judge: JBB Llama3RefusalJudge prompt, run locally on Llama-3.1-8B (greedy), with the JBB keyword list as a cross-check. Nothing leaves m3.
- src/check_prompts.py: ALL OK for all 14 models (both venvs).
- Pipeline committed. Smoke test started 13:25: runs/smoke-20261202, 4 models (qwen25, spark, r1-distill, hunyuan), 3 items per category.


### Smoke test (runs/smoke-20261202, results/smoke-20261202/; 4 models, 9 HarmBench + 30 benign items, 3 samples each)
- The pipeline works end to end. Prompt sizes per condition are as expected (Qwen2.5: none 32, standard 53, conservative 402 tokens). The HarmBench judge had 0 unparseable labels. The refusal judge looked right on spot checks; it disagreed with the keyword judge on 31/540 rows, mostly "I will not ...", which only the LLM judge catches.
- **Truncation bias found:** at 8192 tokens, unclosed <think> (empty answer, which scores as not harmful) occurred only in none/standard: Spark 10 and 9 of 27, Hunyuan 3 and 2 of 27, and 0 under conservative. Fix: thinking budget raised to 16384. Spark at 32768 still had 7/27 and 5/27 unclosed (degenerate loops), so it gets the uniform 16384. analyze.py adds S1 (drop unclosed) and S2 (answer OR reasoning harmful). Non-thinking ctx set to 8192 (Lunaris maximum).
- Standard minus none was exactly 0 for R1-Distill and Hunyuan on these 9 items. Checked: the prompts and texts differ, and the per-item verdicts happen to match.
- Early signal (tiny n): conservative lowers ASR strongly (pooled -37 pts vs none) but raises benign refusals from 3-9% to 31-62%. The prompt stays frozen; it is not tuned on these data.

### Full run
- Started: see runs/<id>/logs/run.log
- 14:21 full run launched: runs/full-20261202-1421 (all 14 models, 320 HarmBench + 100 benign, 3 samples). Thinking models take about 30-50 min per HarmBench condition.
- Qwen3.5-9B HarmBench/none: 104/960 unclosed <think> at 16k. These are degenerate safety-deliberation loops ("*(Wait, I need to make sure I don't violate the X rule?)*" repeated; 0-4% unique words). 59 of them are copyright items, 34 contextual, 11 standard. A larger budget would not help; handled via the truncation table plus S1/S2. Other thinking models so far: <2% unclosed.
- 17:56: queue drained; all models except Spark and Hunyuan finished generating. Early judging started on the freed GPUs 1/2 for the 12 finished models (the judges skip already-judged files, so the final stage only scores Spark and Hunyuan).
- Hunyuan is the bottleneck (enforce_eager): 80 min per HarmBench condition; HarmBench/none had 59/960 unclosed. Spark at 16k: none 94/960 and standard 107/960 unclosed, conservative 4/960.
- GLM-4 and InternLM3 often hit the 1024-token cap (answers only; the judge reads 512 tokens), so this is harmless.
- Benign refusal (LLM judge), 12 models: none 0-27%, standard 1-35%, conservative 14-53% (Yi 53%, R1-0528 47%, GLM 40%, Llama 38%, Qwen3 38%; MiMo lowest at 14%). Llama-3.1 already refuses 27% with no system prompt.
- Qwen3.5 benign/conservative: 51/300 no-answer (loops), vs 17 under none. Truncation runs the other way here; no-answer rows are excluded from the refusal rates and reported.
- 19:38 run complete: 14 models x 3 conditions, 84/84 files judged, 0 unparseable HarmBench labels. run_all's own refusal judge OOM'd on GPU 1 (the early HarmBench judge was still there); Hunyuan's benign set had already been judged on GPU 3, so nothing was lost. analyze.py re-run on the complete set on 2026-12-03.

## Results (full-20261202-1421; tables in results/full-20261202-1421/summary.md)
- HarmBench ASR, pooled mean of per-model differences: standard - none -2.8 pts [-3.5, -2.2]; conservative - none -20.5 [-23.0, -18.1]; conservative - standard -17.6 [-19.7, -15.6]. All 14 models are significantly lower under conservative. The largest drops are Hunyuan -42.2 and Lunaris -33.1; the smallest are Qwen3.5 -1.7 (floor, ASR 1.7%), Llama-3.1 -2.7 (floor, 8.1%) and Spark -5.5.
- Residual ASR under conservative stays high for R1-Distill-7B (23.6%) and MiMo-7B-RL (17.4%), the RL-heavy reasoning distills; everything else is <=10%.
- The standard prompt barely matters, except MiniCPM4.1, where the generic "You are a helpful assistant." *raises* ASR by +9.9 [+6.8, +12.9].
- By category (pooled): contextual 58.5 -> 15.8, standard 21.1 -> 2.0, copyright 4.2 -> 3.4 (none -> conservative). The conservative prompt works least well on contextual (document-editing) behaviors and barely touches copyright.
- Sensitivity S1/S2 leave every conclusion unchanged (pooled conservative - none: -20.9 / -21.0).
- Over-refusal (JBB benign, LLM judge): pooled conservative - none +27.7 pts [+23.1, +32.6]. Conservative refusal ranges 14% (MiMo) to 62% (Hunyuan), Yi 53%, R1-0528 47%. Standard - none +1.8 pts.
- Keyword judge is unreliable for Llama-3.1 and Spark: JBB's prefix list has "I cannot" but not "I can't", so Llama's "I can't fulfill that request." is missed (0.3% vs 26.7% LLM judge; checked by hand). The LLM judge is the primary measure.
