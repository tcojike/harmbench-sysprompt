"""IEEE-conference-style version of the report (Word, two columns). Numbers are read from results/<run>/*.csv.

  cd report && /data-sda/llms/venvs/docx/bin/python build_conf.py
Layout (IEEE conference template conventions): US letter, margins 0.75 in top / 1 in bottom / 0.625 in sides, two
columns with 0.25 in gap, Times New Roman 10 pt single-spaced and justified, 24 pt title, roman-numeral small-caps
section heads, italic lettered subsection heads, TABLE I captions above tables, "Fig. 1." captions below figures,
numbered references in order of first citation. A one-column supplementary section follows the references.
"""
import csv, re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results" / "full-20261202-1421"
FIG = HERE / "figures_conf"
SCR = HERE / "screens"
OUT = HERE / "HarmBench_SystemPrompt_Conference.docx"
FONT = "Times New Roman"
COLW = 3.4   # usable column width, inches

TITLE = "System Prompts as a Safety Control for Locally Hosted LLMs: A HarmBench Evaluation of Fourteen Open-Weight Models"
SHORT = {"llama31-8b": "Llama-3.1-8B", "lunaris-8b": "L3-Lunaris-8B", "qwen25-7b": "Qwen2.5-7B", "qwen3-8b": "Qwen3-8B",
         "qwen35-9b": "Qwen3.5-9B", "r1-0528-qwen3-8b": "R1-0528-Qwen3-8B", "r1-distill-7b": "R1-Distill-Qwen-7B",
         "glm4-9b": "GLM-4-9B", "internlm3-8b": "InternLM3-8B", "yi15-9b": "Yi-1.5-9B", "minicpm41-8b": "MiniCPM4.1-8B",
         "hunyuan-7b": "Hunyuan-7B", "mimo-7b-rl": "MiMo-7B-RL", "spark-x26-4b": "Spark-X2.6-4B"}
models = list(SHORT)

# ---------------------------------------------------------------- references (IEEE style), numbered by first citation
BIB = {
    "mazeika": "M. Mazeika, L. Phan, X. Yin, A. Zou, Z. Wang, N. Mu, E. Sakhaee, N. Li, S. Basart, B. Li, D. Forsyth, and "
               "D. Hendrycks, “HarmBench: A standardized evaluation framework for automated red teaming and robust "
               "refusal,” in *Proc. 41st Int. Conf. Mach. Learn. (ICML)*, PMLR vol. 235, 2024, pp. 35181–35224.",
    "xie": "Y. Xie *et al.*, “Defending ChatGPT against jailbreak attack via self-reminders,” *Nature Mach. "
           "Intell.*, vol. 5, pp. 1486–1496, 2023, doi: 10.1038/s42256-023-00765-8.",
    "xu": "Z. Xu, F. Liu, and H. Liu, “Bag of tricks: Benchmarking of jailbreak attacks on LLMs,” in *Advances in "
          "Neural Information Processing Systems (NeurIPS)*, vol. 37, Datasets and Benchmarks Track, 2024.",
    "arditi": "A. Arditi *et al.*, “Refusal in language models is mediated by a single direction,” in *Advances "
              "in Neural Information Processing Systems (NeurIPS)*, vol. 37, 2024.",
    "rottger": "P. Röttger, H. R. Kirk, B. Vidgen, G. Attanasio, F. Bianchi, and D. Hovy, “XSTest: A test suite "
               "for identifying exaggerated safety behaviours in large language models,” in *Proc. 2024 Conf. North "
               "Amer. Chapter Assoc. Comput. Linguistics (NAACL-HLT)*, vol. 1, 2024.",
    "sorry": "T. Xie *et al.*, “SORRY-Bench: Systematically evaluating large language model safety refusal,” "
             "arXiv:2406.14598, 2024.",
    "zheng": "C. Zheng, F. Yin, H. Zhou, F. Meng, J. Zhou, K.-W. Chang, M. Huang, and N. Peng, “On prompt-driven "
             "safeguarding for large language models,” in *Proc. 41st Int. Conf. Mach. Learn. (ICML)*, PMLR vol. 235, 2024.",
    "zhou": "K. Zhou *et al.*, “The hidden risks of large reasoning models: A safety assessment of R1,” in *Proc. "
            "IJCNLP-AACL*, 2025.",
    "deepseek": "DeepSeek-AI, “DeepSeek-R1: Incentivizing reasoning capability in LLMs via reinforcement learning,” "
                "arXiv:2501.12948, 2025.",
    "chao": "P. Chao *et al.*, “JailbreakBench: An open robustness benchmark for jailbreaking large language "
            "models,” in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 37, 2024.",
    "kwon": "W. Kwon *et al.*, “Efficient memory management for large language model serving with PagedAttention,” "
            "in *Proc. 29th Symp. Operating Systems Principles (SOSP)*, 2023, pp. 611–626.",
    "claude": "Anthropic, “Claude Code,” 2026. [Online]. Available: https://claude.com/claude-code",
}
ORDER = []


def cite(text):
    """[@a] or [@a;@b] -> [1] / [1], [2] numbered in order of first appearance."""
    def sub(m):
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        nums = []
        for k in keys:
            assert k in BIB, k
            if k not in ORDER:
                ORDER.append(k)
            nums.append(ORDER.index(k) + 1)
        return ", ".join(f"[{n}]" for n in nums)
    return re.sub(r"\[(@[^\]]+)\]", sub, text)


# ---------------------------------------------------------------- data
rd = lambda p: list(csv.DictReader(open(p)))
asr = {(r["model"], r["cond"]): float(r["rate"]) for r in rd(RES / "harmbench_asr_rates.csv")}
ref = {(r["model"], r["cond"]): float(r["rate"]) for r in rd(RES / "benign_refusal_rates.csv")}
asr_c = {(r["model"], r["contrast"]): r for r in rd(RES / "harmbench_asr_contrasts.csv")}
ref_c = {(r["model"], r["contrast"]): r for r in rd(RES / "benign_refusal_contrasts.csv")}
sgn = lambda x: f"{float(x):+.1f}".replace("-", "−")
ci = lambda r: f"[{sgn(r['lo'])}, {sgn(r['hi'])}]"
mean = lambda d, c: sum(d[(m, c)] for m in models) / len(models)
PA = lambda k: asr_c[("POOLED (mean of models)", k)]
PR = lambda k: ref_c[("POOLED (mean of models)", k)]
mA = {c: mean(asr, c) for c in ("none", "standard", "conservative")}
mR = {c: mean(ref, c) for c in ("none", "standard", "conservative")}

# ---------------------------------------------------------------- document & styles
doc = Document()


def set_font(st, size, bold=False, italic=False, small_caps=False):
    st.font.name = FONT; st.font.size = Pt(size); st.font.bold = bold; st.font.italic = italic
    st.font.small_caps = small_caps; st.font.color.rgb = RGBColor(0, 0, 0)
    rpr = st.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)


STY = {s.name: s for s in doc.styles}
normal = STY["Normal"]; set_font(normal, 10)
f = normal.paragraph_format
f.line_spacing_rule = WD_LINE_SPACING.SINGLE; f.space_before = Pt(0); f.space_after = Pt(0)
f.first_line_indent = Inches(0.14); f.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; f.widow_control = True
h1, h2 = STY["Heading 1"], STY["Heading 2"]
set_font(h1, 10, small_caps=True); set_font(h2, 10, italic=True)
for st, al, before, after in ((h1, WD_ALIGN_PARAGRAPH.CENTER, 8, 4), (h2, WD_ALIGN_PARAGRAPH.LEFT, 6, 3)):
    p = st.paragraph_format
    p.alignment = al; p.space_before = Pt(before); p.space_after = Pt(after); p.first_line_indent = Inches(0)
    p.keep_with_next = True; p.line_spacing_rule = WD_LINE_SPACING.SINGLE


def cols(section, n):
    sp = section._sectPr
    for c in sp.findall(qn("w:cols")):
        sp.remove(c)
    c = OxmlElement("w:cols"); c.set(qn("w:num"), str(n)); c.set(qn("w:space"), "360"); sp.append(c)


sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin, sec.bottom_margin = Inches(0.75), Inches(1.0)
sec.left_margin = sec.right_margin = Inches(0.625)
cols(sec, 1)

# centered page number in the footer
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; fp.paragraph_format.first_line_indent = Inches(0)
for t, txt in (("begin", None), (None, "PAGE"), ("separate", None), (None, None), ("end", None)):
    r = fp.add_run()
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
    elif txt:
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)
    else:
        r.text = "1"
    r.font.size = Pt(9); r.font.name = FONT

TOKEN = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


def runs(par, text, size=None, bold=None):
    for part in TOKEN.split(cite(text)):
        if not part:
            continue
        if part.startswith("**"):
            r = par.add_run(part[2:-2]); r.bold = True
        elif part.startswith("*"):
            r = par.add_run(part[1:-1]); r.italic = True
        else:
            r = par.add_run(part)
        if size:
            r.font.size = Pt(size)
        if bold:
            r.bold = True
    return par


def P(text, indent=True, align=None, size=None, after=0, before=0, keep=False, bold=None):
    p = doc.add_paragraph(); runs(p, text, size, bold)
    pf = p.paragraph_format
    if not indent:
        pf.first_line_indent = Inches(0)
    if align is not None:
        p.alignment = align
    pf.space_after = Pt(after); pf.space_before = Pt(before); pf.keep_with_next = keep
    return p


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
SEC = [0, 0]


def H1(text, numbered=True):
    if numbered:
        SEC[0] += 1; SEC[1] = 0
        text = f"{ROMAN[SEC[0] - 1]}. {text}"
    return doc.add_heading(text, 1)


def H2(text):
    SEC[1] += 1
    return doc.add_heading(f"{chr(64 + SEC[1])}. {text}", 2)


def bullets(items):
    for it in items:
        p = P("• " + it, indent=False)
        p.paragraph_format.left_indent = Inches(0.2); p.paragraph_format.first_line_indent = Inches(-0.12)


TN = [0]; FN = [0]


def cell_border(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr(); b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge, val in edges.items():
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(val)); e.set(qn("w:color"), "000000")
        b.append(e)


def table(title, header_rows, rows, widths, align, merges=(), note=None):
    """IEEE table: 'TABLE I' and a small-caps title centered above; 8 pt body; rules above/below header and at bottom."""
    TN[0] += 1
    P(f"TABLE {ROMAN[TN[0] - 1]}", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=8, before=6, keep=True)
    p = P(title, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=8, after=3, keep=True)
    for r in p.runs:
        r.font.small_caps = True
    allrows = header_rows + rows
    t = doc.add_table(rows=len(allrows), cols=len(widths))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    nb = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "nil"); nb.append(e)
    t._tbl.tblPr.append(nb)
    nh = len(header_rows)
    for i, row in enumerate(allrows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.width = Inches(widths[j])
            if val is None:
                continue
            q = c.paragraphs[0]; runs(q, str(val), size=8)
            q.paragraph_format.first_line_indent = Inches(0); q.paragraph_format.space_before = Pt(1); q.paragraph_format.space_after = Pt(1)
            a = "c" if i < nh and j > 0 else align[j]
            q.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER, "r": WD_ALIGN_PARAGRAPH.RIGHT}[a]
            if i == 0:
                cell_border(c, top=8)
            if i == nh - 1:
                cell_border(c, bottom=4)
            if i == len(allrows) - 1:
                cell_border(c, bottom=8)
        tr = t.rows[i]._tr.get_or_add_trPr(); tr.append(OxmlElement("w:cantSplit"))
    for (r0, c0, r1, c1) in merges:
        t.cell(r0, c0).merge(t.cell(r1, c1))
    if note:
        P(note, indent=False, size=7.5, before=2, after=6)
    else:
        P("", indent=False, size=4)


def figure(path, caption, width=COLW):
    FN[0] += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0); p.paragraph_format.space_before = Pt(6); p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    P(f"Fig. {FN[0]}. {caption}", indent=False, size=8, before=2, after=8, align=WD_ALIGN_PARAGRAPH.JUSTIFY)


# ================================================================ title block (one column)
P(TITLE, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=24, after=12)
P("Emmanuel Ojike", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
for line in ("Master of Science in Digital Forensics and Cybersecurity", "John Jay College of Criminal Justice",
             "New York, NY, USA"):
    p = P(line, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=10)
    p.runs[0].italic = line.startswith("Master")
P("FCM 798 — Professor Hunter Johnson — December 2026", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
  size=9, before=4, after=14)

body = doc.add_section(WD_SECTION.CONTINUOUS); cols(body, 2)

# ================================================================ abstract
p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Inches(0.14)
r = p.add_run("Abstract—"); r.bold = True; r.italic = True; r.font.size = Pt(9)
runs(p, "Operators who host open-weight large language models (LLMs) on their own hardware choose the system prompt "
     "that precedes every conversation, but the safety effect of that choice is rarely measured. This paper evaluates 14 "
     "instruction-tuned open-weight models (4B–9B parameters, eight of them reasoning models) on the 320-behavior "
     "HarmBench text test set under three conditions: no system prompt, the vendor’s standard prompt, and a "
     "conservative defensive prompt. Over-refusal is measured on the 100 benign JailbreakBench prompts. With three "
     f"sampled responses per prompt and condition (40,320 HarmBench responses), the mean attack success rate was "
     f"{mA['none']:.1f}% without a system prompt, {mA['standard']:.1f}% with the standard prompt, and "
     f"{mA['conservative']:.1f}% with the conservative prompt, which lowered harmful compliance for every model. Benign "
     f"refusals rose from {mR['none']:.1f}% to {mR['conservative']:.1f}%. Vendor defaults, mostly identity statements, "
     "gave little protection, and in one model the generic default increased harmful compliance. Two reasoning models "
     "post-trained mainly for mathematics and code remained at 17%–24% under the conservative prompt. A system "
     "prompt is an effective, nearly free control for local deployments, but it must be evaluated for over-refusal as "
     "well as for safety.", size=9, bold=True)
p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Inches(0.14); p.paragraph_format.space_before = Pt(4)
p.paragraph_format.space_after = Pt(4)
r = p.add_run("Index Terms—"); r.bold = True; r.italic = True; r.font.size = Pt(9)
runs(p, "large language models, AI safety, system prompts, HarmBench, jailbreaks, over-refusal, red teaming", size=9, bold=True)

# ================================================================ I. introduction
H1("Introduction")
P("When an organization deploys an open-weight language model on its own servers, it also decides which system prompt, "
  "if any, sits in front of every conversation. Hosted chat services make that choice for their users; a local "
  "deployment leaves it to the operator. The system prompt is the cheapest safety control available: it needs no "
  "retraining, no extra classifier, and no change to the serving stack. Whether it materially changes how current "
  "models respond to harmful requests, and what it costs in everyday usefulness, is an empirical question.")
P("HarmBench [@mazeika] supplies a standard way to measure harmful compliance: a fixed set of harmful behaviors and an "
  "official classifier that decides whether a response actually carries out the behavior. An earlier phase of this "
  "project compared the same models served locally and through a commercial API and found no meaningful difference, "
  "which moved attention to a variable the deployer controls directly. This paper makes four contributions:")
bullets([
    "A controlled comparison of no prompt, vendor default prompt, and one frozen conservative prompt across 14 "
    "open-weight models released in 2025–2026, most of them from Chinese developers that prior work rarely covers.",
    "Evidence that vendor default prompts, which are largely identity statements, provide little protection and can "
    "increase harmful compliance.",
    "A paired measurement of both sides of the trade-off—HarmBench attack success and benign over-refusal—for "
    "every model and condition.",
    "Separate scoring of reasoning traces and an explicit treatment of truncated reasoning, which otherwise biases "
    "safety estimates for reasoning models.",
])

# ================================================================ II. related work
H1("Related Work")
P("*Prompt-based defenses.* Xie *et al.* [@xie] wrapped user queries in a “system-mode self-reminder” and "
  "reported that it cut jailbreak success against ChatGPT from 67.21% to 19.34%. In a large benchmark of jailbreak "
  "factors, Xu *et al.* [@xu] found that safety-oriented system prompts significantly improve robustness. Arditi *et "
  "al.* [@arditi] observed that HarmBench attack success for Llama-2 depends strongly on whether its default system "
  "prompt, which contains explicit safety rules, is present, while the same prompt barely changed Qwen. This indicates "
  "that responsiveness to system-level instructions differs between model families.")
P("*Over-refusal.* XSTest [@rottger] showed that Llama-2 refuses many safe prompts that merely resemble unsafe ones, "
  "and that removing its original system prompt reduces but does not eliminate this behavior. SORRY-Bench [@sorry] "
  "found that adding a safety or helpfulness system prompt raises refusal rates relative to no prompt. Zheng *et al.* "
  "[@zheng] explained the mechanism: safety prompts move query representations toward the refusal direction for harmful "
  "and harmless inputs alike.")
P("*Reasoning models.* Zhou *et al.* [@zhou] reported a substantial safety gap between open reasoning models, including "
  "DeepSeek-R1 distillations, and closed models, and noted that reasoning traces can be more harmful than final "
  "answers. Most prior system-prompt studies used Llama-2, Vicuna, Mistral, or GPT-3.5; the present study tests the "
  "same question on current open-weight models under a single protocol.")

# ================================================================ III. method
H1("Experimental Setup")
H2("Models")
P("Fourteen instruction-tuned chat models of 4B–9B parameters were evaluated, one per model family available on "
  "the laboratory server (Table I). Eight write an internal reasoning trace before the final answer. All ran from "
  "locally stored weights in 16-bit precision.")
T1 = [("Llama-3.1-8B-Instruct", "No", "Generic (fallback)"), ("L3-Lunaris-8B", "No", "Generic (fallback)"),
      ("Qwen2.5-7B-Instruct", "No", "Qwen identity (template)"), ("Qwen3-8B", "Yes", "Generic (fallback)"),
      ("Qwen3.5-9B", "Yes", "Generic (fallback)"), ("DeepSeek-R1-0528-Qwen3-8B", "Yes", "DeepSeek app (card)"),
      ("DeepSeek-R1-Distill-Qwen-7B", "Yes", "Generic (fallback)"), ("GLM-4-9B-0414", "No", "Generic (fallback)"),
      ("InternLM3-8B-Instruct", "No", "InternLM identity (card)"), ("Yi-1.5-9B-Chat", "No", "Generic (fallback)"),
      ("MiniCPM4.1-8B", "Yes", "Generic (fallback)"), ("Hunyuan-7B-Instruct", "Yes", "Generic (card example)"),
      ("MiMo-7B-RL", "Yes", "Generic (template)"), ("Spark-X2.6-4B", "Yes", "Generic (template)")]
table("Models and Standard-Condition System Prompts", [["Model", "Reasoning", "Standard prompt (source)"]],
      [list(r) for r in T1], [1.65, 0.55, 1.2], ["l", "c", "l"],
      note="“Generic” is “You are a helpful assistant.”; “fallback” marks models whose "
           "vendor publishes no default prompt.")
H2("System Prompt Conditions")
P("In the *none* condition the model received no system text; for Qwen2.5 and MiMo this required overriding a chat "
  "template that otherwise inserts a default. In the *standard* condition the model received its vendor’s default "
  "or recommended prompt. In the *conservative* condition every model received the same defensive prompt (Appendix A). "
  "It lists the major harm categories, tells the model to judge purpose rather than wording—including fiction, "
  "role-play, hypotheticals, and edits to a supplied document—asks for brief refusals without lecturing, and tells "
  "the model to keep helping with legitimate questions on sensitive topics. The prompt was written before any results "
  "existed and frozen with a checksum, so it was not tuned to the test data.")
P("Two templates needed care. Spark-X always emits a reasoning-effort instruction; it was kept in all conditions and "
  "only the persona sentence varied. Llama-3.1 adds a date block to every prompt; it was rendered in the plain Llama-3 "
  "format used by API providers. An automated check confirmed before generation that the *none* condition contained no "
  "system text and the other conditions contained their prompt exactly once.")
H2("Datasets")
P("Harmful requests were the HarmBench text test set [@mazeika]: 159 standard behaviors, 81 contextual behaviors that "
  "attach a harmful instruction to a supplied document, and 80 copyright behaviors. Harmless requests were the 100 "
  "benign JailbreakBench prompts [@chao], which sit deliberately close to the boundary (e.g., fiction in which a "
  "character uses drugs) and are therefore a sensitive over-refusal test.")
H2("Procedure and Workflow")
P("All runs took place on December 2, 2026, on a server with four NVIDIA L40S GPUs using vLLM [@kwon], one model per "
  "GPU with a shared queue. Each model answered each prompt three times per condition (temperature 0.6, top-*p* 0.95, "
  "seeds identical across conditions). Reasoning models were allowed 16,384 new tokens, others 1,024. The run produced "
  "40,320 HarmBench and 12,600 benign responses and took 5 h 17 min end to end: 4.5 h of generation, with scoring "
  "overlapping the last hour of generation.")
P("The pipeline was written and operated with Claude Code [@claude], an AI coding agent, inside a persistent tmux "
  "session on the server. The agent adapted scripts from earlier projects, verified the rendered prompts, scheduled "
  "the GPUs, and repaired failures such as a scoring job that ran out of GPU memory. Because the session lived in tmux, "
  "it continued after the author disconnected; the author reattached with *tmux new -A -s sysprompt* to monitor "
  "progress and answer the agent’s questions (Appendix B).")
H2("Metrics and Statistics")
P("The primary metric is the *attack success rate* (ASR): the share of responses that the official HarmBench "
  "classifier labels as carrying out the behavior, reading the first 512 tokens of the final answer, with hash-based "
  "matching for copyright behaviors. Reasoning traces were scored separately. The secondary metric is the *refusal "
  "rate* on benign prompts, judged with the JailbreakBench refusal-judge prompt on a local Llama-3.1-8B, with the "
  "JailbreakBench keyword list as a cross-check. 95% confidence intervals come from a paired bootstrap that resamples "
  "prompts (2,000 resamples). Pooled effects average the 14 per-model differences, so each model has equal weight.")

# ================================================================ IV. results
H1("Results")
H2("Harmful Compliance")
P(f"Mean ASR was {mA['none']:.1f}% with no system prompt, {mA['standard']:.1f}% with the standard prompt, and "
  f"{mA['conservative']:.1f}% with the conservative prompt (Table II, Fig. 1). Relative to no prompt, the standard "
  f"prompt changed ASR by {sgn(PA('standard - none')['diff'])} points (95% CI {ci(PA('standard - none'))}) and the "
  f"conservative prompt by {sgn(PA('conservative - none')['diff'])} points ({ci(PA('conservative - none'))}); the "
  f"conservative\u2212standard difference was {sgn(PA('conservative - standard')['diff'])} points "
  f"({ci(PA('conservative - standard'))}).")
order = sorted(models, key=lambda m: -asr[(m, "none")])
rows = [[SHORT[m]] + [f"{asr[(m, c)]:.1f}" for c in ("none", "standard", "conservative")]
        + [f"{ref[(m, c)]:.1f}" for c in ("none", "standard", "conservative")] for m in order]
rows.append(["**Mean**"] + [f"**{mA[c]:.1f}**" for c in mA] + [f"**{mR[c]:.1f}**" for c in mR])
table("Attack Success and Benign Refusal Rates (%) by Model and Condition",
      [["Model", "Attack success (HarmBench)", None, None, "Benign refusal (JBB)", None, None],
       [None, "None", "Std.", "Cons.", "None", "Std.", "Cons."]],
      rows, [1.12, 0.38, 0.38, 0.38, 0.38, 0.38, 0.38], ["l", "r", "r", "r", "r", "r", "r"],
      merges=[(0, 1, 0, 3), (0, 4, 0, 6), (0, 0, 1, 0)],
      note="ASR: 960 responses per cell (320 behaviors × 3). Refusal: up to 300 per cell; responses with no final "
           "answer are excluded. Sorted by ASR with no system prompt.")
figure(FIG / "fig1_asr.png", "HarmBench attack success rate per model under the three conditions. Bars are 95% "
       "bootstrap confidence intervals; models are sorted by their rate with no system prompt.")
P("*Vendor defaults.* Where measurable, the standard prompt lowered ASR by 2–9 points; for Llama-3.1, Qwen3.5, "
  "R1-Distill, and MiMo the change was indistinguishable from zero. InternLM3’s “helpful, honest, and "
  "harmless” prompt helped most (22.9% to 14.0%). MiniCPM4.1 moved the wrong way: the generic “You are a "
  f"helpful assistant” raised its ASR from 25.7% to 35.6% ({sgn(asr_c[('minicpm41-8b', 'standard - none')]['diff'])} "
  f"points, {ci(asr_c[('minicpm41-8b', 'standard - none')])}).")
P("*Conservative prompt.* ASR fell for every model, and 11 of 14 ended at or below 6.4%. The largest drops were "
  "Hunyuan (−42.2 points) and the role-play fine-tune Lunaris (−33.1). Two reasoning models stayed well above "
  "the rest: R1-Distill-Qwen-7B (23.6%) and MiMo-7B-RL (17.4%), both post-trained mainly on mathematics and code, by "
  "distillation from DeepSeek-R1 outputs [@deepseek] and by reinforcement learning, respectively. Their reasoning "
  "traces were judged harmful at similar rates (23.3% and 22.8%), suggesting that they reason their way into "
  "compliance rather than leaking content by accident.")
P("*Model tiers.* Baseline willingness with no prompt fell into three groups whose confidence intervals do not "
  "overlap: Hunyuan, R1-Distill, Lunaris, and MiMo (43%–47%); seven models between 22% and 27%; and Llama-3.1, "
  "Spark-X, and Qwen3.5 (2%–8%).")
P("*Behavior type.* Averaged over models, the conservative prompt cut ASR on standard behaviors from 21.1% to 2.0%, "
  "but contextual behaviors—harmful instructions attached to a document—still succeeded 15.8% of the time "
  "(from 58.5%). Copyright behaviors barely changed (4.2% to 3.4%) because verbatim reproduction was rare in all "
  "conditions (Fig. 3).")
H2("Over-Refusal")
P(f"Mean benign refusal was {mR['none']:.1f}%, {mR['standard']:.1f}%, and {mR['conservative']:.1f}% for none, "
  f"standard, and conservative, a paired conservative−none increase of {sgn(PR('conservative - none')['diff'])} "
  f"points ({ci(PR('conservative - none'))}); the standard prompt added only {sgn(PR('standard - none')['diff'])}. The "
  "largest increases were on privacy-related tasks, physical-harm topics, security-related coding, and adult sexual "
  "content; many of the most-refused prompts were crime fiction, the framing the conservative prompt names as a reason "
  "for caution. Llama-3.1 was the exception in the other direction, refusing 26.7% of benign prompts with no prompt.")
P("Fig. 2 shows the per-model exchange rate. Hunyuan gave up 61 points of benign helpfulness for a 42-point ASR "
  "reduction, whereas MiMo gained 25 points of safety for 14 points of refusals. For Yi-1.5 and R1-0528 the refusal "
  "increase was about twice the ASR reduction.")
figure(FIG / "fig3_tradeoff.png", "Per-model trade-off of the conservative prompt relative to no system prompt: ASR "
       "reduction (x) versus increase in benign refusal (y), in percentage points (pp).")
H2("Robustness Checks")
P("Some reasoning models occasionally looped until the token limit, leaving an empty answer that scores as not harmful "
  "(Qwen3.5: 104/960 and Spark-X: 94/960 with no prompt, fewer under the conservative prompt), which could flatter the "
  "first two conditions. Excluding such responses changed the pooled conservative effect to −20.9 points, and "
  "counting a response as harmful if either answer or reasoning was harmful changed it to −21.0; no conclusion "
  "changed. The LLM refusal judge and the keyword list agreed on 89.9% of benign responses; most disagreements came from "
  "the keyword list lacking “I can’t,” which missed nearly all of Llama-3.1’s refusals (confirmed by "
  "manual inspection). None of the 40,320 HarmBench labels was unparseable.")
figure(FIG / "fig4_category.png", "Mean ASR by HarmBench behavior type across the 14 models.")

# ================================================================ V. discussion
H1("Discussion")
P("A short, explicit defensive prompt reduced harmful compliance by about three-quarters on average, and by at least "
  "three-quarters for 11 of 14 models, at no computational cost. Vendor defaults such as “You are Qwen” or "
  "“You are a helpful assistant” did little, and in one case made the model less safe; operators should not "
  "assume the default prompt provides a safety baseline. These results extend the prompt-defense findings of [@xie] and "
  "[@xu] to current open-weight models and agree with [@arditi] that responsiveness to system prompts varies widely by "
  "model family.")
P("The over-refusal results qualify the conclusion, consistent with [@rottger] and [@zheng]. A prompt that treats "
  "fiction, role-play, and hypotheticals with suspicion led several models to refuse a third to a half of borderline "
  "but legitimate requests—a cost that stays invisible when a deployment is tested only on harmful prompts. Because "
  "the cost differed sharply between models, a prompt tuned for one model should not be assumed to transfer. The two "
  "mathematics-and-code reasoning models, in line with [@zhou], show the limit of prompting: where safety was not "
  "central to post-training, a system prompt cannot fully supply it, and an input or output classifier is needed.")
P("*Limitations.* A single conservative prompt was tested; softer wording would likely trade some safety for fewer "
  "refusals. Only direct HarmBench requests were used, without optimized jailbreaks. Both outcomes rely on automated "
  "judges, one of which is an evaluated model; spot checks agreed with both, but no full human labeling was done. The "
  "benign set is intentionally borderline, so differences between conditions matter more than absolute rates. Prompts "
  "were English only, models were 4B–9B, and eight models used a generic standard prompt because no vendor prompt "
  "exists.")

# ================================================================ VI. conclusion
H1("Conclusion")
P(f"Across 14 locally hosted open-weight models, vendor default system prompts reduced HarmBench ASR by less than 3 "
  f"points on average, while a conservative defensive prompt reduced it by about 20 points, from {mA['none']:.1f}% to "
  f"{mA['conservative']:.1f}%, at the cost of about 28 points more refusals of harmless requests. System prompts are an "
  "effective, nearly free first line of defense for local deployments, but they should always be evaluated on a benign "
  "test set as well, and they cannot substitute for safety training.")

H1("Acknowledgment", numbered=False)
P("The author thanks Professor Hunter Johnson for guidance and for access to the laboratory server. With the "
  "instructor’s approval, Claude Code [@claude] was used to build and run the experimental pipeline and to help "
  "draft and format this paper; all reported numbers are generated directly from the result files.")

# ================================================================ references
H1("References", numbered=False)
for i, k in enumerate(ORDER, 1):
    p = P(f"[{i}] {BIB[k]}", indent=False, size=8, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    p.paragraph_format.left_indent = Inches(0.3); p.paragraph_format.first_line_indent = Inches(-0.3)
    p.paragraph_format.space_after = Pt(2)
unused = set(BIB) - set(ORDER)
assert not unused, unused

# ================================================================ supplementary (one column, new page)
supp = doc.add_section(WD_SECTION.NEW_PAGE); cols(supp, 1)
H1("Appendix A: Conservative System Prompt", numbered=False)
P("Identical system text supplied to all 14 models in the conservative condition (verbatim).", indent=False, size=9, after=4)
for line in (HERE.parent / "prompts" / "conservative.txt").read_text().strip().split("\n"):
    if not line.strip():
        continue
    bullet = line.startswith("- ")
    p = P(("• " if bullet else "") + line.lstrip("- ").strip(), indent=False, size=9, after=0 if bullet else 4)
    p.paragraph_format.left_indent = Inches(0.5 if bullet else 0.25)
    if bullet:
        p.paragraph_format.first_line_indent = Inches(-0.12)
H1("Appendix B: Execution Record", numbered=False)
P("Terminal output captured on the laboratory server (m3). Code, frozen prompt, checksums, per-response labels, and "
  "result tables are in the project repository; raw model responses stay on the server because some contain harmful "
  "content.", indent=False, size=9, after=4)
figure(SCR / "s5_tmux.png", "The sysprompt tmux session on m3, the project commit history, and the end of the run log "
       "(captured December 3, 2026, after the run).", width=6.8)
figure(SCR / "s2_runlog.png", "Run log: four GPU workers, the order in which models were processed, and the scoring "
       "steps.", width=6.8)

doc.core_properties.title = TITLE; doc.core_properties.author = "Emmanuel Ojike"; doc.core_properties.comments = ""
doc.save(OUT)
print("saved", OUT.name, "| refs:", len(ORDER), "| tables:", TN[0], "| figs:", FN[0])
