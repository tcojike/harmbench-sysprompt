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
