"""Build an editable ACL LaTeX source and an ACL-style reading PDF from paper.md.

The PDF is made locally with ReportLab because TeX is not installed in this
workspace. For exact ACL typesetting, compile paper.tex with the included
unmodified acl.sty in a TeX distribution or Overleaf.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, FrameBreak, NextPageTemplate, PageTemplate,
    KeepTogether, Paragraph, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "paper.md"
TEX = ROOT / "paper.tex"
PDF = ROOT / "Final_Project_Report.pdf"


def parse_source():
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    title = lines[0].removeprefix("# ").strip()
    author = lines[2].strip().removesuffix("<br>").strip()
    institution = lines[3].strip().removesuffix("<br>").strip()
    instructor = lines[4].strip()
    blocks = []
    paragraph = []
    index = 5

    def flush():
        if paragraph:
            blocks.append(("paragraph", " ".join(part.strip() for part in paragraph)))
            paragraph.clear()

    while index < len(lines):
        line = lines[index].strip()
        if not line:
            flush()
            index += 1
            continue
        if line.startswith("### "):
            flush()
            blocks.append(("subheading", line[4:]))
        elif line.startswith("## "):
            flush()
            blocks.append(("heading", line[3:]))
        elif line.startswith("| "):
            flush()
            table = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    table.append(cells)
                index += 1
            blocks.append(("table", table))
            continue
        elif line.startswith("- "):
            flush()
            blocks.append(("reference", line[2:]))
        else:
            paragraph.append(line)
        index += 1
    flush()
    # Keep each caption with its table.
    merged = []
    for kind, value in blocks:
        if kind == "paragraph" and value.startswith("Table ") and merged and merged[-1][0] == "table":
            previous = merged.pop()[1]
            merged.append(("table", (previous, value)))
        else:
            merged.append((kind, value))
    return title, author, institution, instructor, merged


INLINE = r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)"
APPENDIX = re.compile(r"^Appendix [A-Z]:\s+")


def tex_escape(value):
    return (value.replace("\\", r"\textbackslash{}")
            .replace("&", r"\&").replace("%", r"\%").replace("$", r"\$")
            .replace("#", r"\#").replace("_", r"\_")
            .replace("{", r"\{").replace("}", r"\}")
            .replace("\u03ba", r"$\kappa$").replace("\u03c6", r"$\phi$"))


def tex_inline(value):
    pieces = re.split(INLINE, value)
    output = []
    for piece in pieces:
        if piece.startswith("`") and piece.endswith("`"):
            output.append(r"\texttt{" + tex_escape(piece[1:-1]) + "}")
        elif piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            output.append(r"\textbf{" + tex_escape(piece[2:-2]) + "}")
        elif piece.startswith("*") and piece.endswith("*"):
            output.append(r"\emph{" + tex_escape(piece[1:-1]) + "}")
        else:
            output.append(tex_escape(piece))
    return "".join(output)


def make_tex(title, author, institution, instructor, blocks):
    out = [
        r"\documentclass[11pt]{article}",
        r"\usepackage{acl}",
        r"\usepackage{times}",
        r"\usepackage{latexsym}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage{microtype}",
        r"\usepackage{booktabs}",
        r"\usepackage{graphicx}",
        r"\usepackage{url}",
        r"\title{" + tex_escape(title) + "}",
        r"\author{" + tex_escape(author) + r" \\ " + tex_escape(institution)
        + r" \\ " + tex_escape(instructor) + "}",
        r"\begin{document}", r"\maketitle",
    ]
    abstract_open = False
    refs = False
    appendix = False
    for kind, value in blocks:
        if kind == "heading":
            if abstract_open:
                out.append(r"\end{abstract}")
                abstract_open = False
            if value == "Abstract":
                out.append(r"\begin{abstract}")
                abstract_open = True
            elif value == "References":
                out.append(r"\section*{References}")
                refs = True
            elif APPENDIX.match(value):
                if not appendix:
                    out.append(r"\appendix")
                    appendix = True
                out.append(r"\section{" + tex_escape(APPENDIX.sub("", value)) + "}")
            elif value in {"Limitations", "Reproducibility"}:
                out.append(r"\section*{" + tex_escape(value) + "}")
            else:
                out.append(r"\section{" + tex_escape(re.sub(r"^\d+\s+", "", value)) + "}")
        elif kind == "subheading":
            out.append(r"\subsection{" + tex_escape(re.sub(r"^\d+(?:\.\d+)*\s+", "", value)) + "}")
        elif kind == "paragraph":
            out.append(tex_inline(value) + "\n")
        elif kind == "table":
            rows, caption = value
            columns = "l" + "r" * (len(rows[0]) - 1)
            caption_text = re.sub(r"^Table\s+\d+:\s*", "", caption)
            out += [r"\begin{table}[h]" if appendix else r"\begin{table}[t]", r"\centering\small",
                    r"\caption{" + tex_inline(caption_text) + "}",
                    r"\resizebox{\columnwidth}{!}{%", r"\begin{tabular}{" + columns + "}", r"\toprule"]
            for row_index, row in enumerate(rows):
                out.append(" & ".join(tex_inline(cell) for cell in row) + r" \\")
                if row_index == 0:
                    out.append(r"\midrule")
            out += [r"\bottomrule", r"\end{tabular}}", r"\end{table}"]
        elif kind == "reference":
            match = re.search(r"https?://\S+$", value)
            if match:
                content = tex_inline(value[:match.start()].rstrip()) + " " + r"\url{" + match.group() + "}"
            else:
                content = tex_inline(value)
            out.append(r"\noindent " + content + r"\par\smallskip")
    if abstract_open:
        out.append(r"\end{abstract}")
    if not refs:
        raise ValueError("The report needs a References section")
    out.append(r"\end{document}")
    TEX.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


def pdf_inline(value):
    pieces = re.split(INLINE, value)
    output = []
    for piece in pieces:
        if piece.startswith("`") and piece.endswith("`"):
            output.append("<font name='Courier' size='8.5'>" + html.escape(piece[1:-1]) + "</font>")
        elif piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            output.append("<b>" + html.escape(piece[2:-2]) + "</b>")
        elif piece.startswith("*") and piece.endswith("*"):
            output.append("<i>" + html.escape(piece[1:-1]) + "</i>")
        else:
            output.append(html.escape(piece))
    return "".join(output)


def register_fonts():
    # Windows first, then the macOS location of the same Times New Roman files.
    candidates = [
        (Path(r"C:\Windows\Fonts"), ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")),
        (Path("/System/Library/Fonts/Supplemental"),
         ("Times New Roman.ttf", "Times New Roman Bold.ttf",
          "Times New Roman Italic.ttf", "Times New Roman Bold Italic.ttf")),
    ]
    for font_dir, files in candidates:
        if all((font_dir / name).exists() for name in files):
            break
    else:
        raise FileNotFoundError("Times New Roman font files were not found")
    for name, file in zip(("TimesNew", "TimesNew-Bold", "TimesNew-Italic", "TimesNew-BoldItalic"), files):
        pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
    pdfmetrics.registerFontFamily("TimesNew", normal="TimesNew", bold="TimesNew-Bold",
                                  italic="TimesNew-Italic", boldItalic="TimesNew-BoldItalic")


def make_pdf(title, author, institution, instructor, blocks):
    register_fonts()
    width, height = letter
    margin = 0.78 * inch
    gap = 0.25 * inch
    column = (width - 2 * margin - gap) / 2
    title_frame = Frame(margin, 9.02 * inch, width - 2 * margin, 1.22 * inch,
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    first_left = Frame(margin, 0.72 * inch, column, 8.25 * inch,
                       leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    first_right = Frame(margin + column + gap, 0.72 * inch, column, 8.25 * inch,
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    normal_left = Frame(margin, 0.72 * inch, column, 9.53 * inch,
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    normal_right = Frame(margin + column + gap, 0.72 * inch, column, 9.53 * inch,
                         leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("TimesNew", 8)
        canvas.setFillColor(colors.HexColor("#444444"))
        canvas.drawString(margin, 0.42 * inch, "CS 546 Final Project Report")
        canvas.drawRightString(width - margin, 0.42 * inch, str(doc.page))
        canvas.restoreState()

    doc = BaseDocTemplate(str(PDF), pagesize=letter, title=title, author=author,
                          leftMargin=margin, rightMargin=margin, topMargin=0.75 * inch,
                          bottomMargin=0.72 * inch)
    doc.addPageTemplates([
        PageTemplate(id="First", frames=[title_frame, first_left, first_right], onPage=footer),
        PageTemplate(id="Normal", frames=[normal_left, normal_right], onPage=footer),
    ])
    style = {
        "title": ParagraphStyle("Title", fontName="TimesNew-Bold", fontSize=17, leading=19,
                                alignment=TA_CENTER, spaceAfter=8),
        "author": ParagraphStyle("Author", fontName="TimesNew", fontSize=10.5, leading=12,
                                 alignment=TA_CENTER, spaceAfter=2),
        "institution": ParagraphStyle("Institution", fontName="TimesNew", fontSize=9.5, leading=11,
                                      alignment=TA_CENTER, spaceAfter=2),
        "instructor": ParagraphStyle("Instructor", fontName="TimesNew", fontSize=9.5, leading=11,
                                     alignment=TA_CENTER),
        "body": ParagraphStyle("Body", fontName="TimesNew", fontSize=9.5, leading=11,
                               alignment=TA_LEFT, spaceAfter=4.5, splitLongWords=1),
        "heading": ParagraphStyle("Heading", fontName="TimesNew-Bold", fontSize=11.5,
                                  leading=13, spaceBefore=7, spaceAfter=4, keepWithNext=1),
        "subheading": ParagraphStyle("Subheading", fontName="TimesNew-Bold", fontSize=10.5,
                                     leading=12, spaceBefore=6, spaceAfter=3, keepWithNext=1),
        "table": ParagraphStyle("TableCell", fontName="TimesNew", fontSize=8.5, leading=10,
                                alignment=TA_LEFT),
        "caption": ParagraphStyle("Caption", fontName="TimesNew-Italic", fontSize=8.5,
                                  leading=10, spaceBefore=4, spaceAfter=7),
        "reference": ParagraphStyle("Reference", fontName="TimesNew", fontSize=8.8,
                                    leading=9.8, leftIndent=7, firstLineIndent=-7, spaceAfter=4),
    }
    story = [NextPageTemplate("Normal"), Paragraph(html.escape(title), style["title"]),
             Paragraph(html.escape(author), style["author"]),
             Paragraph(html.escape(institution), style["institution"]),
             Paragraph(html.escape(instructor), style["instructor"]), FrameBreak()]
    appendix_started = False
    for kind, value in blocks:
        if kind in {"heading", "subheading"}:
            if kind == "heading" and APPENDIX.match(value) and not appendix_started:
                # Start the appendix in a fresh column so it is not split from its heading.
                appendix_started = True
                story.append(FrameBreak())
            story.append(Paragraph(html.escape(value), style[kind]))
        elif kind == "paragraph":
            story.append(Paragraph(pdf_inline(value), style["body"]))
        elif kind == "table":
            rows, caption = value
            # Size the value columns to their widest line; the label column takes the rest.
            def cell_width(cell):
                # A header such as "Qwen `qwen-flash`" may break before the code part.
                return max(pdfmetrics.stringWidth(part.replace("*", "").strip("` "),
                                                  "Courier" if "`" in part else "TimesNew-Bold", 8.5)
                           for part in re.split(r" (?=`)", cell))
            value_widths = [max(cell_width(row[i]) for row in rows) + 10 for i in range(1, len(rows[0]))]
            column_widths = [max(column - sum(value_widths), column * 0.25)] + value_widths
            cells = [[Paragraph(pdf_inline(cell), style["table"]) for cell in row] for row in rows]
            table = Table(cells, colWidths=column_widths, hAlign="LEFT", repeatRows=1,
                          style=TableStyle([
                              ("LINEABOVE", (0, 0), (-1, 0), 0.6, colors.black),
                              ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
                              ("LINEBELOW", (0, -1), (-1, -1), 0.6, colors.black),
                              ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 3),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                              ("TOPPADDING", (0, 0), (-1, -1), 2),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                          ]))
            story.append(KeepTogether([table, Paragraph(pdf_inline(caption), style["caption"])]))
        elif kind == "reference":
            match = re.search(r"https?://\S+$", value)
            if match:
                content = pdf_inline(value[:match.start()].rstrip()) + " "
                content += f'<link href="{html.escape(match.group(), quote=True)}" color="#244f9c">[link]</link>'
            else:
                content = pdf_inline(value)
            story.append(Paragraph(content, style["reference"]))
    doc.build(story)


if __name__ == "__main__":
    document = parse_source()
    make_tex(*document)
    make_pdf(*document)
    print(f"Wrote {TEX} and {PDF}")
