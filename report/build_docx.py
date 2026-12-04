"""report.md -> report.docx: pandoc for the content, then python-docx for layout (fonts, table borders, captions).

  cd report && /data-sda/llms/venvs/docx/bin/python build_docx.py
"""
import subprocess
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

subprocess.run(["pandoc", "report.md", "-o", "_raw.docx", "--resource-path=."], check=True)
doc = Document("_raw.docx")

for s in doc.sections:
    s.left_margin = s.right_margin = Cm(2.3); s.top_margin = s.bottom_margin = Cm(2.2)

BODY, HEAD = "Cambria", "Calibri"
STY = {s.name: s for s in doc.styles}   # by display name (python-docx lower-cases built-in heading names)
def font(style, name, size, bold=None, color=None):
    st = STY[style]; st.font.name = name; st.font.size = Pt(size)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if bold is not None: st.font.bold = bold
    if color: st.font.color.rgb = RGBColor.from_string(color)
for st in ("Normal", "Body Text", "First Paragraph", "Compact", "Block Text"):
    if st in [s.name for s in doc.styles]:
        font(st, BODY, 11)
        STY[st].paragraph_format.space_after = Pt(6)
        STY[st].paragraph_format.line_spacing = 1.15
font("Title", HEAD, 20, True, "1F3864"); font("Subtitle", HEAD, 12.5, False, "404040")
font("Author", BODY, 11); font("Date", BODY, 11)
font("Heading 1", HEAD, 15, True, "1F3864"); font("Heading 2", HEAD, 12.5, True, "2E5597")
for st in ("Title", "Subtitle", "Author", "Date"):
    STY[st].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
if "Image Caption" in [s.name for s in doc.styles]:
    font("Image Caption", BODY, 9.5, False, "404040"); STY["Image Caption"].font.italic = True


def borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge, sz in (("top", 8), ("bottom", 8), ("insideH", 4), ("left", 0), ("right", 0), ("insideV", 0)):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single" if sz else "nil"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), "808080")
        b.append(e)
    tblPr.append(b)


for tbl in doc.tables:
    borders(tbl); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(tbl.rows):
        for cell in row.cells:
            if i == 0:   # header shading
                sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "DCE6F2")
                cell._tc.get_or_add_tcPr().append(sh)
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                for r in p.runs:
                    r.font.size = Pt(9); r.font.name = BODY
                    if i == 0: r.font.bold = True

# bold "Table N." caption paragraphs keep with the table that follows
for p in doc.paragraphs:
    if p.text.startswith("Table ") and p.runs and p.runs[0].bold:
        p.paragraph_format.keep_with_next = True
        for r in p.runs: r.font.size = Pt(10)

doc.core_properties.title = "System Prompts as a Safety Control for Locally Hosted Language Models"
doc.core_properties.author = ""
doc.core_properties.comments = ""
doc.save("HarmBench_SystemPrompt_Report.docx")
print("saved HarmBench_SystemPrompt_Report.docx")
