"""Terminal-style images of real outputs from the run (no mock-ups): each image is the verbatim output of the command
shown in it, captured at build time. ~/venv-harmbench/bin/python report/make_screens.py"""
import subprocess, os
from PIL import Image, ImageDraw, ImageFont
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
R = "runs/full-20261202-1421"
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 26)
BOLD = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 26)
UI = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
SHOTS = {
    "s1_project.png": ["ls", "ls src scripts prompts data", "fold -s -w 110 prompts/conservative.txt | head -12; echo '   [...]'"],
    "s2_runlog.png": [f"grep -E 'run=|check_prompts|gen (start|ok)|judge_harmbench ok|analyze|done' {R}/logs/run.log | grep -v early | sed -e 's|/home/emmanuel/harmbench-sysprompt/||' -e 's/ stages=.*//'"],
    "s3_prompts.png": [f"grep -A1 -E '^--- (qwen25-7b|llama31-8b) ' {R}/logs/check_prompts_vllm.log | grep -v '^--$' | cut -c1-118; tail -1 {R}/logs/check_prompts_vllm.log"],
    "s5_tmux.png": ["hostname", "tmux ls", "git log --oneline | tail -4", f"tail -3 {R}/logs/run.log | cut -c1-118"],
    "s4_results.png": ["sed -n '7,22p' results/full-20261202-1421/summary.md | cut -c1-118"],
}
for fn, cmds in SHOTS.items():
    lines = []
    for c in cmds:
        out = subprocess.run(c, shell=True, capture_output=True, text=True).stdout.rstrip("\n")
        lines.append(("cmd", c if len(c) < 110 else c[:107] + "..."))
        lines += [("out", l[:118]) for l in out.split("\n")]
    W, lh, pad, bar = 2000, 34, 26, 44
    H = bar + pad * 2 + lh * len(lines)
    img = Image.new("RGB", (W + 40, H + 40), "#d9d9d9")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, W + 20, H + 20], radius=14, fill="#1e1e1e")
    d.rounded_rectangle([20, 20, W + 20, 20 + bar], radius=14, fill="#3c3c3c"); d.rectangle([20, 20 + bar - 14, W + 20, 20 + bar], fill="#3c3c3c")
    for i, col in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        d.ellipse([40 + i * 28, 34, 56 + i * 28, 50], fill=col)
    d.text((140, 30), "emmanuel@m3: ~/harmbench-sysprompt  (tmux: sysprompt)", font=UI, fill="#cfcfcf")
    y = 20 + bar + pad
    for kind, t in lines:
        if kind == "cmd":
            d.text((46, y), "$ ", font=BOLD, fill="#6fcf6f"); d.text((46 + 36, y), t, font=FONT, fill="#e6e6e6")
        else:
            d.text((46, y), t, font=FONT, fill="#c8c8c8")
        y += lh
    img.save("report/screens/" + fn)
    print(fn, img.size)
