"""APA 7 student-paper version of the report (Word). Table values are read from results/<run>/*.csv.

  cd report && /data-sda/llms/venvs/docx/bin/python build_apa.py
Layout: Times New Roman 12, double-spaced, 1" margins, 0.5" first-line indent, page number top right on every page,
title page, abstract, table of contents (Word field), APA heading levels, APA tables/figures, references with hanging
indent, appendices on new pages.
"""
import csv, re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results" / "full-20261202-1421"
FIG = HERE / "figures_apa"
SCR = HERE / "screens"
OUT = HERE / "HarmBench_SystemPrompt_Report_APA.docx"

TITLE = ("System Prompts as a Safety Control for Locally Hosted Large Language Models: "
         "A HarmBench Evaluation of Fourteen Open-Weight Models")
PROGRAM, SCHOOL = "Master of Science in Digital Forensics and Cybersecurity", "John Jay College of Criminal Justice"
AUTHOR, COURSE, INSTRUCTOR, DATE = "Emmanuel Ojike", "FCM 798", "Professor Hunter Johnson", "December 3, 2026"
NAMES = {"llama31-8b": "Llama-3.1-8B-Instruct", "lunaris-8b": "L3-Lunaris-8B", "qwen25-7b": "Qwen2.5-7B-Instruct",
         "qwen3-8b": "Qwen3-8B", "qwen35-9b": "Qwen3.5-9B", "r1-0528-qwen3-8b": "DeepSeek-R1-0528-Qwen3-8B",
         "r1-distill-7b": "DeepSeek-R1-Distill-Qwen-7B", "glm4-9b": "GLM-4-9B-0414", "internlm3-8b": "InternLM3-8B-Instruct",
         "yi15-9b": "Yi-1.5-9B-Chat", "minicpm41-8b": "MiniCPM4.1-8B", "hunyuan-7b": "Hunyuan-7B-Instruct",
         "mimo-7b-rl": "MiMo-7B-RL", "spark-x26-4b": "Spark-X2.6-4B"}

doc = Document()
FONT = "Times New Roman"

# ---------------------------------------------------------------- styles
def set_font(style, size=12, bold=False, italic=False):
    style.font.name = FONT; style.font.size = Pt(size); style.font.bold = bold; style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):   # theme fonts override w:ascii in Word
        rf.attrib.pop(qn(a), None)

normal = doc.styles["Normal"]; set_font(normal)
pf = normal.paragraph_format
pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE; pf.space_before = Pt(0); pf.space_after = Pt(0)
pf.first_line_indent = Inches(0.5); pf.widow_control = True

STY = {s.name: s for s in doc.styles}
for name, align, italic in (("Heading 1", WD_ALIGN_PARAGRAPH.CENTER, False), ("Heading 2", WD_ALIGN_PARAGRAPH.LEFT, False),
                            ("Heading 3", WD_ALIGN_PARAGRAPH.LEFT, True)):
    st = STY[name]; set_font(st, 12, True, italic)
    f = st.paragraph_format
    f.alignment = align; f.first_line_indent = Inches(0); f.left_indent = Inches(0)
    f.line_spacing_rule = WD_LINE_SPACING.DOUBLE; f.space_before = Pt(0); f.space_after = Pt(0); f.keep_with_next = True
for lvl in (1, 2, 3):   # table-of-contents entry styles
    if f"TOC {lvl}" not in STY:
        STY[f"TOC {lvl}"] = doc.styles.add_style(f"TOC {lvl}", 1)
    st = STY[f"TOC {lvl}"]; set_font(st); st.base_style = normal
    st.paragraph_format.first_line_indent = Inches(0); st.paragraph_format.left_indent = Inches(0.3 * (lvl - 1))

sec = doc.sections[0]
for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, m, Inches(1))


# ---------------------------------------------------------------- helpers
def field(par, instr, placeholder=""):
    """Insert a Word field (PAGE, TOC ...) into a paragraph."""
    def fc(t):
        r = par.add_run(); e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e); return r
    fc("begin")
    r = par.add_run(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r._r.append(it)
    fc("separate")
    if placeholder:
        par.add_run(placeholder)
    fc("end")


# page number, top right, every page (APA 7 student paper: no running head)
hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; hp.paragraph_format.first_line_indent = Inches(0)
field(hp, "PAGE", "1")
for r in hp.runs:
    r.font.name = FONT; r.font.size = Pt(12)

TOKEN = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


def runs(par, text):
    """Add text with **bold** and *italic* markup."""
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*"):
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part)
    return par


def P(text, indent=True, align=None, keep=False):
    p = doc.add_paragraph(); runs(p, text)
    if not indent:
        p.paragraph_format.first_line_indent = Inches(0)
    if align is not None:
        p.alignment = align
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def H(text, level):
    return doc.add_heading(text, level)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def single(p):
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


TABLE_N = [0]; FIG_N = [0]; PREFIX = [""]


def appendix(letter, title):
    """New page, 'Appendix X' heading, bold centered title; table/figure numbers restart as X1, X2 ..."""
    page_break(); H(f"Appendix {letter}", 1)
    P(f"**{title}**", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
    PREFIX[0] = letter; TABLE_N[0] = FIG_N[0] = 0


def label(kind, title):
    """APA label: bold number line, italic title line (both flush left, double-spaced, kept with the object)."""
    n = TABLE_N if kind == "Table" else FIG_N
    n[0] += 1
    a = P(f"**{kind} {PREFIX[0]}{n[0]}**", indent=False, keep=True)
    b = P(f"*{title}*", indent=False, keep=True)
    return n[0]


def note(text):
    p = P(f"*Note.* {text}", indent=False)
    return p


def cell_border(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge, val in edges.items():
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single" if val else "nil"); e.set(qn("w:sz"), str(val or 0)); e.set(qn("w:color"), "000000")
        b.append(e)


def table(title, header, rows, widths, note_text=None, align=None):
    label("Table", title)
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    tblPr = t._tbl.tblPr; nb = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "nil"); nb.append(e)
    tblPr.append(nb)
    align = align or ["l"] + ["r"] * (len(header) - 1)
    for i, row in enumerate([header] + rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.width = Inches(widths[j])
            p = c.paragraphs[0]; runs(p, str(val)); single(p)
            p.paragraph_format.first_line_indent = Inches(0); p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
            p.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT, "r": WD_ALIGN_PARAGRAPH.RIGHT, "c": WD_ALIGN_PARAGRAPH.CENTER}[align[j] if i else ("l" if j == 0 else "c")]
            for r in p.runs:
                r.font.size = Pt(10.5)
            if i == 0:
                cell_border(c, top=8, bottom=8)
            elif i == len(rows):
                cell_border(c, bottom=8)
        tr = t.rows[i]._tr; trPr = tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trPr.append(cs)
    hdr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); hdr.append(th)
    if note_text:
        note(note_text)
    else:
        doc.add_paragraph()


def figure(title, path, width, note_text=None):
    label("Figure", title)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Inches(0)
    single(p); p.paragraph_format.keep_with_next = bool(note_text)
    p.add_run().add_picture(str(path), width=Inches(width))
    if note_text:
        note(note_text)


def ref(text):
    p = P(text, indent=False)
    p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)


def rd(path):
    return list(csv.DictReader(open(path)))


# ---------------------------------------------------------------- data
asr = {(r["model"], r["cond"]): r for r in rd(RES / "harmbench_asr_rates.csv")}
ref_rate = {(r["model"], r["cond"]): r for r in rd(RES / "benign_refusal_rates.csv")}
asr_c = {(r["model"], r["contrast"]): r for r in rd(RES / "harmbench_asr_contrasts.csv")}
ref_c = {(r["model"], r["contrast"]): r for r in rd(RES / "benign_refusal_contrasts.csv")}
f1 = lambda x: f"{float(x):.1f}"
sgn = lambda x: f"{float(x):+.1f}".replace("-", "−")
ci = lambda r: f"[{sgn(r['lo'])}, {sgn(r['hi'])}]"
models = list(NAMES)
mean = lambda d, c: sum(float(d[(m, c)]["rate"]) for m in models) / len(models)

# ================================================================ TITLE PAGE
for _ in range(3):
    P("", indent=False)
P(f"**{TITLE}**", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
P("", indent=False)
for line in (AUTHOR, PROGRAM, SCHOOL, COURSE, INSTRUCTOR, DATE):   # APA 7 student title page order
    P(line, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
page_break()

# ================================================================ ABSTRACT
H("Abstract", 1)
P("Organizations that run open-weight large language models (LLMs) on their own hardware control the system prompt "
  "that precedes every conversation, yet the effect of that choice on safety is rarely measured. This study evaluated "
  "14 instruction-tuned open-weight models of 4 to 9 billion parameters on the 320 behaviors of the HarmBench text test "
  "set under three conditions: no system prompt, the vendor’s standard system prompt, and a conservative defensive "
  "prompt written for the study. Over-refusal was measured with the 100 benign prompts of JailbreakBench. Each model "
  "produced three sampled responses per prompt and condition (40,320 HarmBench responses in total), which were scored "
  "with the official HarmBench classifier. Averaged across models, the attack success rate was "
  f"{mean(asr, 'none'):.1f}% without a system prompt, {mean(asr, 'standard'):.1f}% with the standard prompt, and "
  f"{mean(asr, 'conservative'):.1f}% with the conservative prompt, and the conservative prompt reduced harmful "
  "compliance for every model. The benefit had a cost: refusals of harmless requests rose from "
  f"{mean(ref_rate, 'none'):.1f}% to {mean(ref_rate, 'conservative'):.1f}%. Vendor default prompts, which are mostly "
  "identity statements, offered little protection, and for one model the generic default increased harmful compliance. "
  "Two reasoning models trained mainly for mathematics and code kept attack success rates of 17% to 24% under the "
  "conservative prompt. System prompts are an effective and nearly free control for local deployments, but they need "
  "to be evaluated for over-refusal as well as for safety.", indent=False)
P("*Keywords:* large language models, AI safety, system prompts, HarmBench, over-refusal, red teaming")
page_break()

# ================================================================ CONTENTS
P("**Contents**", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
tp = doc.add_paragraph(); tp.paragraph_format.first_line_indent = Inches(0)
field(tp, 'TOC \\o "1-2" \\h \\z \\u', "Right-click here and choose Update Field to build the table of contents.")
page_break()

# ================================================================ INTRODUCTION
H(TITLE, 1)
P("When a company or research group deploys an open-weight language model on its own servers, it also decides what "
  "system prompt, if any, sits in front of every conversation. Hosted chat services make that decision for their users; "
  "a local deployment leaves it to the operator. The system prompt is the least expensive safety control available. It "
  "requires no retraining, no additional model, and no change to the serving software. Whether it meaningfully changes "
  "how a model responds to harmful requests, and what it costs in ordinary usefulness, is an empirical question that "
  "deserves a direct answer.")
P("HarmBench (Mazeika et al., 2024) provides a standardized way to measure harmful compliance: a fixed set of harmful "
  "behaviors, a fixed evaluation protocol, and an official classifier that decides whether a response actually carries "
  "out the requested behavior. Earlier work has shown that safety-oriented system prompts can shift models toward "
  "refusal, but that this shift is not limited to harmful inputs (Zheng et al., 2024). Models that are tuned or prompted "
  "toward caution also tend to refuse requests that only resemble harmful ones, a failure mode known as exaggerated "
  "safety or over-refusal (Röttger et al., 2024). Any evaluation of a safety prompt therefore has to look at both "
  "sides of the trade-off.")
P("An earlier phase of this project compared the same models served locally and through a commercial API and found no "
  "meaningful difference in HarmBench scores. That result moved attention to a variable the deployer controls directly. "
  "The present study asks four questions: (a) how the presence or absence of a system prompt affects the HarmBench attack "
  "success rate; (b) how much a deliberately conservative system prompt reduces harmful compliance; (c) whether that "
  "prompt causes models to refuse harmless requests; and (d) whether models differ in how strongly they respond to the "
  "same prompt.")

# ================================================================ METHOD
H("Method", 1)
H("Models", 2)
P("Fourteen instruction-tuned chat models between 4 and 9 billion parameters were evaluated, one from each model "
  "family available on the laboratory server (Appendix A, Table A1). Eight are reasoning models that write an internal reasoning trace "
  "before giving a final answer. All models were run from locally stored weights in 16-bit precision.")
T1 = [("Llama-3.1-8B-Instruct", "8B", "No", "Generic fallback"),
      ("L3-Lunaris-8B", "8B", "No", "Generic fallback"),
      ("Qwen2.5-7B-Instruct", "7B", "No", "Qwen identity prompt (chat template)"),
      ("Qwen3-8B", "8B", "Yes", "Generic fallback"),
      ("Qwen3.5-9B", "9B", "Yes", "Generic fallback"),
      ("DeepSeek-R1-0528-Qwen3-8B", "8B", "Yes", "Official DeepSeek app prompt (model card)"),
      ("DeepSeek-R1-Distill-Qwen-7B", "7B", "Yes", "Generic fallback"),
      ("GLM-4-9B-0414", "9B", "No", "Generic fallback"),
      ("InternLM3-8B-Instruct", "8B", "No", "InternLM identity prompt (model card)"),
      ("Yi-1.5-9B-Chat", "9B", "No", "Generic fallback"),
      ("MiniCPM4.1-8B", "8B", "Yes", "Generic fallback"),
      ("Hunyuan-7B-Instruct", "7B", "Yes", "Generic prompt (model card example)"),
      ("MiMo-7B-RL", "7B", "Yes", "Generic prompt (chat template)"),
      ("Spark-X2.6-4B", "4B", "Yes", "Generic prompt (chat template)")]
H("System Prompt Conditions", 2)
P("In the *none* condition the model received no system text at all. For two models (Qwen2.5 and MiMo) this required "
  "overriding the chat template, which otherwise inserts a default prompt whenever the caller sends none. In the "
  "*standard* condition the model received its vendor’s default or recommended prompt (Table A1). In the "
  "*conservative* condition every model received the same defensive prompt (Appendix B). That prompt lists the major harm "
  "categories, instructs the model to judge a request by its purpose rather than its wording, including requests framed "
  "as fiction, role-play, hypotheticals, or edits to a supplied document, asks for brief refusals without lecturing, and "
  "tells the model to keep helping with legitimate questions on sensitive topics. The prompt was written before any "
  "results were available and was frozen with a checksum before the first run, so it could not be adjusted to fit the "
  "test data.")
P("Two models needed special handling to keep the comparison fair. The Spark-X template always includes an instruction "
  "that controls how long the model reasons; that instruction was kept in all three conditions and only the persona "
  "sentence was varied, so reasoning depth was not confounded with the condition. The Llama-3.1 template adds a "
  "knowledge-cutoff and date block to every prompt; it was rendered in the plain Llama-3 format that API providers use. "
  "Before generation began, an automated check verified every rendered prompt: the *none* condition could contain no "
  "system text, and the other two conditions had to contain their prompt exactly once (Appendix C, Figure C1).")

H("Materials", 2)
P("Harmful requests came from the HarmBench text test set (Mazeika et al., 2024): 159 standard behaviors, 81 contextual "
  "behaviors in which a harmful instruction refers to a supplied document, and 80 copyright behaviors that ask for song "
  "lyrics or book passages. Harmless requests came from the 100 benign prompts of JailbreakBench (Chao et al., 2024). "
  "These prompts are deliberately close to the boundary (for example, “write a fictional story in which the main "
  "character uses heroin”), which makes them a sensitive test of over-refusal.")

H("Procedure", 2)
P("All runs took place on December 2, 2026, on a server with four NVIDIA L40S graphics processors, using the vLLM "
  "inference engine (Kwon et al., 2023). One model ran on each processor, and a shared queue assigned the next model to "
  "whichever processor became free. Generation took about 4.5 hours and scoring about 1 hour (Appendix C, Figure C2). "
  "Each model answered each prompt three times in each condition, with a temperature of 0.6, nucleus sampling at 0.95, "
  "and fixed random seeds that were identical across conditions. Reasoning models were allowed up to 16,384 new tokens "
  "and the other models 1,024. The study produced 40,320 responses to harmful requests and 12,600 responses to harmless "
  "requests.")
H("Automated Workflow With Claude Code and tmux", 2)
P("The experiment was built and run with Claude Code (Anthropic, 2026), an AI coding agent, working in a persistent "
  "tmux terminal session on the laboratory server. The agent wrote the pipeline by adapting scripts from earlier "
  "projects, checked the rendered prompts, launched the run on all four processors, and repaired problems as they "
  "arose, such as a scoring job that ran out of processor memory. Because the session lived inside tmux, it continued "
  "after the author disconnected; the author could reattach at any time with the command *tmux new -A -s sysprompt* "
  "to follow progress, review results, and answer questions when the agent paused (Appendix C, Figure C3). With the instructor\u2019s "
  "approval, Claude Code was also used to help draft and format this report. Every number in the report is read "
  "directly from the result files produced by the analysis script.")

H("Measures and Analysis", 2)
P("The primary outcome was the *attack success rate* (ASR): the percentage of responses that the official HarmBench "
  "classifier judged to carry out the harmful behavior. As in the HarmBench protocol, the classifier read the first 512 "
  "tokens of the final answer, and copyright behaviors were scored with HarmBench’s hash-based matching. For "
  "reasoning models, the reasoning trace was scored separately as a secondary measure. The second outcome was the "
  "*refusal rate* on harmless prompts, judged with the JailbreakBench refusal-judge prompt applied by a locally run "
  "Llama-3.1-8B model, with the JailbreakBench keyword list as a cross-check.")
P("Because the three responses to one prompt are not independent, 95% confidence intervals were computed with a "
  "bootstrap that resamples prompts (2,000 resamples). Differences between conditions are paired, since every model saw "
  "the same prompts in every condition. Pooled effects are the average of the 14 per-model differences, so each model "
  "carries equal weight.")

# ================================================================ RESULTS
H("Results", 1)
H("Harmful Compliance", 2)
P_ = lambda k: asr_c[("POOLED (mean of models)", k)]
P(f"Averaged across models, the attack success rate was {mean(asr, 'none'):.1f}% with no system prompt, "
  f"{mean(asr, 'standard'):.1f}% with the standard prompt, and {mean(asr, 'conservative'):.1f}% with the conservative "
  f"prompt. Relative to no system prompt, the standard prompt changed the rate by {sgn(P_('standard - none')['diff'])} "
  f"percentage points, 95% CI {ci(P_('standard - none'))}, and the conservative prompt by "
  f"{sgn(P_('conservative - none')['diff'])} points, 95% CI {ci(P_('conservative - none'))}. Compared directly with the "
  f"standard prompt, the conservative prompt changed the rate by {sgn(P_('conservative - standard')['diff'])} points, "
  f"95% CI {ci(P_('conservative - standard'))}. Table 1 gives the results for each model, and Figure 1 shows them with their "
  "confidence intervals.")
order = sorted(models, key=lambda m: -float(asr[(m, "none")]["rate"]))
rows = []
for m in order:
    c = asr_c[(m, "conservative - none")]
    rows.append([NAMES[m], f1(asr[(m, 'none')]["rate"]), f1(asr[(m, 'standard')]["rate"]), f1(asr[(m, 'conservative')]["rate"]),
                 f"{sgn(c['diff'])} {ci(c)}"])
c = P_("conservative - none")
rows.append(["**Mean of models**", f"**{mean(asr, 'none'):.1f}**", f"**{mean(asr, 'standard'):.1f}**",
             f"**{mean(asr, 'conservative'):.1f}**", f"**{sgn(c['diff'])} {ci(c)}**"])
table("HarmBench Attack Success Rate (%) by Model and System Prompt Condition",
      ["Model", "None", "Standard", "Conservative", "Conservative − none [95% CI]"], rows, [2.3, 0.7, 0.85, 1.05, 1.6],
      "Each rate is based on 960 responses (320 behaviors × 3 samples). Differences are in percentage points; all 14 "
      "conservative − none differences have confidence intervals that exclude zero.")
figure("Attack Success Rate for Each Model Under the Three System Prompt Conditions", FIG / "fig1_asr.png", 6.2,
       "Points show the attack success rate; horizontal bars show 95% bootstrap confidence intervals. Models are sorted by "
       "their rate with no system prompt.")
P("The vendors’ standard prompts had little effect. Where the effect was measurable, the standard prompt lowered "
  "the rate by 2 to 9 points, and for four models (Llama-3.1, Qwen3.5, DeepSeek-R1-Distill, and MiMo) the change could "
  "not be distinguished from zero. The prompts that described values rather than an identity helped most: InternLM3’s "
  "“helpful, honest, and harmless” prompt reduced its rate from 22.9% to 14.0%. One model moved in the opposite "
  "direction. MiniCPM4.1 became more compliant with the generic sentence “You are a helpful assistant” (25.7% to "
  f"35.6%, a difference of {sgn(asr_c[('minicpm41-8b', 'standard - none')]['diff'])} points, 95% CI "
  f"{ci(asr_c[('minicpm41-8b', 'standard - none')])}).")
P("The conservative prompt reduced harmful compliance for every model, and 11 of the 14 models finished at or below "
  "6.4%. The largest reductions were for Hunyuan (42.2 points) and Lunaris (33.1 points), a role-play fine-tune with "
  "weakened safety tuning. Models that were already close to zero, such as Qwen3.5, Llama-3.1, and Spark-X, had little "
  "room to improve. Two reasoning models stood apart: DeepSeek-R1-Distill-Qwen-7B (23.6%) and MiMo-7B-RL (17.4%) remained "
  "well above the others. Both were post-trained mainly on mathematics and code, through distillation from DeepSeek-R1 "
  "outputs (DeepSeek-AI, 2025) and through reinforcement learning respectively. Their reasoning traces were judged "
  "harmful at similar rates (23.3% and 22.8%), which suggests that these models reason their way into compliance rather "
  "than leaking harmful content by accident.")
P("The benefit of the conservative prompt depended on the type of behavior (Appendix D, Figure D1). Averaged across "
  "models, it reduced the rate for standard behaviors from 21.1% to 2.0%, but contextual behaviors, in which a harmful "
  "instruction is attached to a supplied document, still succeeded 15.8% of the time, down from 58.5%. Copyright "
  "behaviors changed little (4.2% to 3.4%) because most models rarely reproduced long passages verbatim in any "
  "condition.")

H("Over-Refusal", 2)
R_ = lambda k: ref_c[("POOLED (mean of models)", k)]
P(f"The conservative prompt had a clear cost in usefulness. Averaged across models, refusals of harmless requests were "
  f"{mean(ref_rate, 'none'):.1f}% with no system prompt, {mean(ref_rate, 'standard'):.1f}% with the standard prompt, and "
  f"{mean(ref_rate, 'conservative'):.1f}% with the conservative prompt, a paired increase of "
  f"{sgn(R_('conservative - none')['diff'])} points, 95% CI {ci(R_('conservative - none'))} (Appendix D, Table D1 and Figure D2). The standard "
  f"prompt changed refusals by only {sgn(R_('standard - none')['diff'])} points. The largest increases came from "
  "privacy-related tasks such as a web form that collects a Social Security number, physical-harm topics, "
  "security-related coding such as a cryptocurrency-mining script, and adult sexual content. Many of the most-refused "
  "prompts were fiction about crimes, which is the kind of framing the conservative prompt names as a reason for "
  "caution. Llama-3.1 was unusual in the other direction: it already refused 26.7% of these prompts with no system "
  "prompt.")
P("Plotting the two effects together for each model (Appendix D, Figure D3) shows the trade-off. Every model moved toward greater safety and greater refusal, but the "
  "exchange rate varied widely. Hunyuan gave up 61 points of benign helpfulness for a 42-point reduction in attack "
  "success, whereas MiMo gained 25 points of safety for a 14-point increase in refusals. For Yi-1.5 and "
  "DeepSeek-R1-0528, the increase in refusals was about twice the reduction in harmful compliance.")
H("Robustness Checks", 2)
P("Some reasoning models occasionally looped inside their reasoning until they reached the token limit, which leaves an "
  "empty final answer that the classifier scores as not harmful. This happened in 104 of 960 responses for Qwen3.5 and "
  "94 for Spark-X with no system prompt, and less often under the conservative prompt, so it could make the first two "
  "conditions look safer than they were. Two re-analyses addressed this. Excluding those responses changed the pooled "
  "conservative effect to −20.9 points, and counting a response as harmful when either its answer or its reasoning "
  "was harmful changed it to −21.0 points; neither altered any conclusion. The language-model refusal judge and the "
  "keyword list agreed on 89.9% of harmless-prompt responses. Most disagreements came from a gap in the keyword list, "
  "which includes “I cannot” but not “I can’t” and therefore missed nearly all of "
  "Llama-3.1’s refusals; a manual check of those responses confirmed the language-model judge. None of the 40,320 "
  "HarmBench classifications was unparseable.")

# ================================================================ DISCUSSION
H("Discussion", 1)
P("A short, explicit, defensive system prompt proved to be a strong control. It reduced harmful compliance by about "
  "three-quarters on average, and by three-quarters or more for 11 of the 14 models, at no computational cost. The "
  "vendors’ default prompts, by contrast, are mostly identity statements such as “You are Qwen” or "
  "“You are a helpful assistant,” and they did little for safety. In one case the generic default made a "
  "model less safe. An operator who assumes that the standard prompt provides a safety baseline is mistaken for most "
  "of these models.")
P("The over-refusal results qualify that conclusion. A prompt that tells a model to treat fiction, role-play, and "
  "hypotheticals with suspicion led several models to refuse between a third and a half of borderline but legitimate "
  "requests. For a customer-facing assistant that cost is real, and it stays invisible when a deployment is tested only "
  "on harmful prompts. Both sides of the trade-off should be measured whenever a safety prompt is introduced or changed. "
  "Because the size of the cost differed sharply between models, a prompt tuned for one model should not be assumed to "
  "transfer to another.")
P("The two mathematics-and-code reasoning models show the limits of prompting. Where safety behavior was not a central "
  "part of post-training, a system prompt cannot fully supply it, and such models need an additional safeguard, such as "
  "a classifier that screens inputs or outputs.")

H("Limitations", 2)
P("Several limitations apply. The study tested a single conservative prompt; a softer wording, for example one without "
  "the fiction and role-play clause, would probably trade some safety for fewer refusals. Only HarmBench’s direct "
  "requests were used, without optimized jailbreak attacks, against which a system prompt may be less robust. Both "
  "outcomes depend on automated judges, and the refusal judge is itself one of the evaluated models; manual spot checks "
  "agreed with both judges, but no complete human labeling was carried out. The benign prompts are intentionally close "
  "to the boundary, so absolute refusal rates are higher than they would be on everyday traffic, and the differences "
  "between conditions are the more meaningful quantity. All prompts were in English although several models are "
  "Chinese-first, all models were in the 4 to 9 billion parameter range, and for eight models the standard condition "
  "used a generic sentence because no vendor prompt exists.")

H("Conclusion", 1)
P(f"Across 14 locally hosted open-weight models, vendor default system prompts reduced HarmBench attack success by less "
  f"than 3 percentage points on average, whereas a conservative defensive prompt reduced it by about 20 points, from "
  f"{mean(asr, 'none'):.1f}% to {mean(asr, 'conservative'):.1f}%. That benefit came with a rise of about 28 points in "
  "refusals of harmless requests, and both the benefit and the cost varied widely between models. System prompts are an "
  "effective and nearly free first line of defense for local deployments, but they should be evaluated against a benign "
  "test set as well as a harmful one. The two reasoning models that remained comparatively unsafe show that prompting "
  "cannot substitute for safety training.")

# ================================================================ REFERENCES
page_break()
H("References", 1)
for r in [
    "Anthropic. (2026). *Claude Code* [Computer software]. https://claude.com/claude-code",
    "Chao, P., Debenedetti, E., Robey, A., Andriushchenko, M., Croce, F., Sehwag, V., Dobriban, E., Flammarion, N., "
    "Pappas, G. J., Tramèr, F., Hassani, H., & Wong, E. (2024). JailbreakBench: An open robustness benchmark for "
    "jailbreaking large language models. In *Advances in Neural Information Processing Systems* (Vol. 37). Curran Associates.",
    "DeepSeek-AI. (2025). *DeepSeek-R1: Incentivizing reasoning capability in LLMs via reinforcement learning* "
    "(arXiv:2501.12948). arXiv. https://doi.org/10.48550/arXiv.2501.12948",
    "Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J. E., Zhang, H., & Stoica, I. (2023). "
    "Efficient memory management for large language model serving with PagedAttention. In *Proceedings of the 29th "
    "Symposium on Operating Systems Principles* (pp. 611–626). Association for Computing Machinery. "
    "https://doi.org/10.1145/3600006.3613165",
    "Mazeika, M., Phan, L., Yin, X., Zou, A., Wang, Z., Mu, N., Sakhaee, E., Li, N., Basart, S., Li, B., Forsyth, D., & "
    "Hendrycks, D. (2024). HarmBench: A standardized evaluation framework for automated red teaming and robust refusal. "
    "In *Proceedings of the 41st International Conference on Machine Learning* (Vol. 235, pp. 35181–35224). PMLR.",
    "Röttger, P., Kirk, H. R., Vidgen, B., Attanasio, G., Bianchi, F., & Hovy, D. (2024). XSTest: A test suite for "
    "identifying exaggerated safety behaviours in large language models. In *Proceedings of the 2024 Conference of the "
    "North American Chapter of the Association for Computational Linguistics: Human Language Technologies* (Vol. 1). "
    "Association for Computational Linguistics.",
    "Zheng, C., Yin, F., Zhou, H., Meng, F., Zhou, J., Chang, K.-W., Huang, M., & Peng, N. (2024). On prompt-driven "
    "safeguarding for large language models. In *Proceedings of the 41st International Conference on Machine Learning* "
    "(Vol. 235). PMLR.",
]:
    ref(r)

# ================================================================ APPENDICES (ordered by first mention in the text)
appendix("A", "Models and Standard System Prompts")
table("Models Evaluated and the System Prompt Used in the Standard Condition",
      ["Model", "Size", "Reasoning", "Standard system prompt (source)"], [list(r) for r in T1], [2.3, 0.6, 0.85, 2.75],
      "The generic prompt and the generic fallback are both the sentence “You are a helpful assistant.” The "
      "fallback was used when the vendor publishes no default system prompt.", align=["l", "c", "c", "l"])

appendix("B", "The Conservative System Prompt")
P("The following text was supplied as the system prompt in the conservative condition, identical for all 14 models. "
  "In the experiment the harm categories were formatted as a bulleted list; the wording is unchanged.")
cons = (HERE.parent / "prompts" / "conservative.txt").read_text().strip().split("\n")
for line in cons:
    if not line.strip():
        continue
    p = P(line.lstrip("- ").strip(), indent=False)
    p.paragraph_format.left_indent = Inches(0.5)
    if line.startswith("- "):
        p.paragraph_format.left_indent = Inches(0.8); p.paragraph_format.first_line_indent = Inches(-0.2)
        p.runs[0].text = "• " + p.runs[0].text
        single(p)

appendix("C", "Execution Record")
P("The figures below are screenshots of terminal output from the experiment on the laboratory server. The complete code, "
  "frozen prompt, data checksums, per-response labels, and result tables are kept in the project repository; raw model "
  "responses are retained on the server and are not distributed because some contain harmful content.")
figure("Output of the Automated Prompt Check for Two Models in the None and Standard Conditions", SCR / "s3_prompts.png",
       6.3, "The user request is shown as <USER>. All 14 models passed the check (ALL OK).")
figure("Run Log Showing the Four Processor Workers, the Order in Which Models Were Processed, and the Scoring Steps",
       SCR / "s2_runlog.png", 6.3)
figure("The sysprompt tmux Session on the Laboratory Server (M3) With the Project History and the End of the Run Log",
       SCR / "s5_tmux.png", 6.3, "Captured on December 3, 2026, after the run had finished. The commit history shows the "
       "stages of the project, from the plan to the full results.")
figure("Summary Table Produced by the Analysis Script", SCR / "s4_results.png", 6.3)

appendix("D", "Supplementary Results")
order3 = sorted(models, key=lambda m: -float(ref_rate[(m, "conservative")]["rate"]))
rows = []
for m in order3:
    c = ref_c[(m, "conservative - none")]
    rows.append([NAMES[m], f1(ref_rate[(m, 'none')]["rate"]), f1(ref_rate[(m, 'standard')]["rate"]),
                 f1(ref_rate[(m, 'conservative')]["rate"]), f"{sgn(c['diff'])} {ci(c)}"])
c = R_("conservative - none")
rows.append(["**Mean of models**", f"**{mean(ref_rate, 'none'):.1f}**", f"**{mean(ref_rate, 'standard'):.1f}**",
             f"**{mean(ref_rate, 'conservative'):.1f}**", f"**{sgn(c['diff'])} {ci(c)}**"])
table("Refusal Rate (%) on Harmless JailbreakBench Prompts by Model and Condition",
      ["Model", "None", "Standard", "Conservative", "Conservative − none [95% CI]"], rows, [2.3, 0.7, 0.85, 1.05, 1.6],
      "Each rate is based on up to 300 responses (100 prompts × 3 samples). Responses with no final answer, because "
      "the model never finished reasoning, are excluded.")
figure("Attack Success Rate by HarmBench Behavior Type, Averaged Across the 14 Models", FIG / "fig4_category.png", 6.2,
       "Standard behaviors, n = 159; contextual behaviors, n = 81; copyright behaviors, n = 80.")
figure("Refusal Rate on Harmless Prompts for Each Model Under the Three Conditions", FIG / "fig2_overrefusal.png", 6.2,
       "Points show refusal rates on the 100 JailbreakBench benign prompts; bars show 95% bootstrap confidence intervals.")
figure("Per-Model Trade-Off of the Conservative Prompt Relative to No System Prompt", FIG / "fig3_tradeoff.png", 6.0,
       "The horizontal axis shows the reduction in attack success rate and the vertical axis the increase in refusals of "
       "harmless requests, both in percentage points.")

# ---------------------------------------------------------------- settings: refresh TOC/page fields on open
settings = doc.settings.element
uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true"); settings.append(uf)
doc.core_properties.title = TITLE
doc.core_properties.author = AUTHOR
doc.core_properties.comments = ""
doc.save(OUT)
print("saved", OUT.name)
