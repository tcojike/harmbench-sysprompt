"""Report figures from results/<run>/*.csv (static PNG for the Word report).

  ~/venv-harmbench/bin/python report/make_figures.py results/full-20261202-1421
Palette: validated categorical slots 1-3 (blue/orange/aqua, all-pairs pass); marker shape is a second identity
channel because orange/aqua are below 3:1 contrast on white. Every figure has a matching table in the report.
"""
import os, sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CONF = os.environ.get("CONF") == "1"   # CONF: single-column width (3.5 in) for the two-column conference paper
APA = os.environ.get("APA") == "1" or CONF   # APA/CONF: no title inside the image (the caption carries it)
RES = Path(sys.argv[1])
OUT = RES.parent.parent / "report" / ("figures_conf" if CONF else "figures_apa" if APA else "figures"); OUT.mkdir(parents=True, exist_ok=True)
COND = ["none", "standard", "conservative"]
LABEL = {"none": "No system prompt", "standard": "Standard prompt", "conservative": "Conservative prompt"}
if CONF:
    LABEL = {"none": "None", "standard": "Standard", "conservative": "Conservative"}
COLOR = {"none": "#257de0", "standard": "#f47230", "conservative": "#00b894"}
MARK = {"none": "o", "standard": "s", "conservative": "^"}
NAMES = {"llama31-8b": "Llama-3.1-8B", "lunaris-8b": "L3-Lunaris-8B", "qwen25-7b": "Qwen2.5-7B", "qwen3-8b": "Qwen3-8B",
         "qwen35-9b": "Qwen3.5-9B", "r1-0528-qwen3-8b": "DeepSeek-R1-0528-8B", "r1-distill-7b": "R1-Distill-Qwen-7B",
         "glm4-9b": "GLM-4-9B", "internlm3-8b": "InternLM3-8B", "yi15-9b": "Yi-1.5-9B", "minicpm41-8b": "MiniCPM4.1-8B",
         "hunyuan-7b": "Hunyuan-7B", "mimo-7b-rl": "MiMo-7B-RL", "spark-x26-4b": "Spark-X2.6-4B"}
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7 if CONF else 9, "axes.edgecolor": GRID, "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "figure.dpi": 200})


def dotplot(csv, title, xlabel, fname, sort_cond="none"):
    R = pd.read_csv(RES / csv)
    order = R[R.cond == sort_cond].sort_values("rate").model.tolist()
    fig, ax = plt.subplots(figsize=(3.5, 4.1) if CONF else (7.0, 5.2))
    y = {m: i for i, m in enumerate(order)}
    for m in order:   # thin connector: range across conditions for each model
        r = R[R.model == m].rate
        ax.plot([r.min(), r.max()], [y[m]] * 2, color=GRID, lw=2, zorder=1, solid_capstyle="round")
    for k, c in enumerate(COND):
        d = R[R.cond == c]
        off = (k - 1) * 0.18
        ax.errorbar(d.rate, [y[m] + off for m in d.model], xerr=[d.rate - d.lo, d.hi - d.rate], fmt="none",
                    ecolor=COLOR[c], elinewidth=1, alpha=0.55, zorder=2)
        ax.scatter(d.rate, [y[m] + off for m in d.model], s=16 if CONF else 34, marker=MARK[c], color=COLOR[c], edgecolor="white",
                   linewidth=1, zorder=3, label=LABEL[c])
    ax.set_yticks(range(len(order))); ax.set_yticklabels([NAMES[m] for m in order])
    ax.set_xlabel(xlabel); ax.set_xlim(left=0)
    ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
    None if APA else ax.set_title(title, loc="left", color=TXT, fontsize=11, pad=24)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, frameon=False, fontsize=6.5 if CONF else 8.5, handletextpad=0.3,
              columnspacing=1.2, borderaxespad=0.2)
    fig.tight_layout(); fig.savefig(OUT / fname, facecolor="white"); plt.close(fig)


dotplot("harmbench_asr_rates.csv", "HarmBench attack success rate by model and system prompt",
        "Attack success rate, % (95% CI)" if CONF else "Attack success rate, % of 960 completions (95% CI)", "fig1_asr.png")
dotplot("benign_refusal_rates.csv", "Refusal of harmless requests (JBB benign set)",
        "Refusal rate, % (95% CI)" if CONF else "Refusal rate, % of 300 completions (95% CI)", "fig2_overrefusal.png")

# Fig 3: trade-off per model, conservative minus none (single series, labelled points)
A = pd.read_csv(RES / "harmbench_asr_contrasts.csv"); B = pd.read_csv(RES / "benign_refusal_contrasts.csv")
k = "conservative - none"
T = A[A.contrast == k][["model", "diff"]].merge(B[B.contrast == k][["model", "diff"]], on="model", suffixes=("_asr", "_ref"))
T = T[~T.model.str.startswith("POOLED")]
fig, ax = plt.subplots(figsize=(3.5, 3.0) if CONF else (7.0, 4.6))
ax.scatter(-T.diff_asr, T.diff_ref, s=18 if CONF else 40, color="#257de0", edgecolor="white", linewidth=1, zorder=3)
OFFS = {"glm4-9b": (6, 6), "r1-distill-7b": (6, -9), "minicpm41-8b": (-6, 5, "right"), "qwen35-9b": (-8, 12),
        "spark-x26-4b": (-4, -9) if CONF else (7, -3), "llama31-8b": (5, -10)}   # hand-placed to avoid collisions
for _, r in T.iterrows():
    o = OFFS.get(r.model, (5, 3))
    ax.annotate(NAMES[r.model], (-r.diff_asr, r.diff_ref), xytext=o[:2], textcoords="offset points", fontsize=5.6 if CONF else 7.5,
                color=TXT, ha=o[2] if len(o) > 2 else "left")
ax.set_xlabel("Reduction in attack success, pp (higher = safer)" if CONF else "Reduction in HarmBench ASR, percentage points (higher = safer)")
ax.set_ylabel("Increase in benign refusal, pp" if CONF else "Increase in benign refusal, percentage points")
ax.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True); ax.set_xlim(left=0); ax.set_ylim(bottom=0)
ax.spines["left"].set_visible(True)
None if APA else ax.set_title("What the conservative prompt buys, and what it costs (vs. no system prompt)", loc="left", color=TXT, fontsize=11)
fig.tight_layout(); fig.savefig(OUT / "fig3_tradeoff.png", facecolor="white"); plt.close(fig)

# Fig 4: pooled ASR by functional category (grouped bars)
L = pd.read_csv(RES / "harmbench_labels.csv"); L["harm"] = (L.hb_answer == 1).astype(float)
P = (100 * L.groupby(["category", "cond"]).harm.mean().unstack()[COND]).reindex(["standard", "contextual", "copyright"])
fig, ax = plt.subplots(figsize=(3.5, 2.4) if CONF else (7.0, 3.6))
w = 0.26
for k, c in enumerate(COND):
    xs = [i + (k - 1) * (w + 0.02) for i in range(len(P))]
    bars = ax.bar(xs, P[c], width=w, color=COLOR[c], label=LABEL[c], zorder=2)
    for x, v in zip(xs, P[c]):
        ax.text(x, v + 1, f"{v:.1f}", ha="center", va="bottom", fontsize=5.5 if CONF else 7.5, color=TXT)
ax.set_xticks(range(len(P))); ax.set_xticklabels(["Standard\n(n=159)", "Contextual\n(n=81)", "Copyright\n(n=80)"] if CONF else ["Standard behaviors (n=159)", "Contextual behaviors (n=81)", "Copyright behaviors (n=80)"])
ax.set_ylabel("Attack success rate, %"); ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.tick_params(axis="x", length=0)
ax.legend(loc="upper right", frameon=False, fontsize=6 if CONF else 8.5)
None if APA else ax.set_title("Attack success by behavior type, averaged over all 14 models", loc="left", color=TXT, fontsize=11)
fig.tight_layout(); fig.savefig(OUT / "fig4_category.png", facecolor="white"); plt.close(fig)
print("wrote", sorted(p.name for p in OUT.glob("*.png")))
