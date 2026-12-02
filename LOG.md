# Experiment log (newest last)

## 2026-12-02: investigation and plan
- Created `~/harmbench-sysprompt` (git, raw completions gitignored).
- Inventoried `~/llms` → `/data-sda/llms`: 22 cached HF chat models plus 2 in `models_xavier/`. All weights are present. Standard system prompts were extracted from chat templates and READMEs (PLAN.md §3).
- Found reusable pipeline pieces in `~/chinese-llm-audit` (per-model vLLM quirks, think splitting, judge) and in `~/harmbench-local-vs-api/exp2` (Llama rendering).
- Drafted `prompts/conservative.txt` (not tuned on HarmBench).
- User decisions (PLAN.md §7): 14 core models; generic "You are a helpful assistant." as the fallback standard prompt; T 0.6 with 3 seeds; plus the benign over-refusal check (JBB 100).
- Next: write src/ (conditions, generate, check_prompts, judge, analyze), then a smoke test (2 models × 3 conditions × 10 behaviors).

## Results
_(none yet)_
