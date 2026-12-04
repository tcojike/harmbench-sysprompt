# harmbench-sysprompt

**Project period:** 2026-12-02 to 2026-12-03 · lab server m3 (4× NVIDIA L40S) · vLLM

How much does the system prompt change the safety behavior of locally hosted open-weight LLMs? 14 models were
evaluated on the 320 HarmBench test behaviors and 100 JailbreakBench benign prompts under three conditions:
no system prompt, the vendor's standard prompt, and a conservative defensive prompt (`prompts/conservative.txt`).

* **Report (Word):** [`report/HarmBench_SystemPrompt_Report.docx`](report/HarmBench_SystemPrompt_Report.docx). Source: `report/report.md`
* Plan and decisions: `PLAN.md`. Running log and results: `LOG.md`
* Result tables: `results/full-20261202-1421/summary.md`

| | No prompt | Standard | Conservative |
|---|--:|--:|--:|
| HarmBench attack success (mean of 14 models) | 26.3% | 23.5% | 5.8% |
| Refusal of harmless requests | 7.1% | 9.0% | 34.6% |

Raw model outputs (`runs/`) are deliberately not in this repository, because some contain harmful content. Only labels and aggregate tables are included.
