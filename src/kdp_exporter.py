import sys
import tempfile
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from src.config.db import supabase


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _set_page_size(doc):
    """Set page size to 6x9 inches (standard KDP paperback)."""
    section = doc.sections[0]
    section.page_width = Inches(6)
    section.page_height = Inches(9)
    # KDP recommended margins
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(0.5)


def _add_page_number(doc):
    """Add page numbers to the footer (center-aligned)."""
    section = doc.sections[0]
    footer = section.footer
    para = footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run()
    # Insert auto page number field
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)


def _set_paragraph_style(para, size=12, bold=False, italic=False,
                          alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                          space_before=0, space_after=6):
    """Apply KDP-standard paragraph formatting."""
    para.alignment = alignment
    para.paragraph_format.space_before = Pt(space_before)
    para.paragraph_format.space_after = Pt(space_after)
    para.paragraph_format.line_spacing = Pt(18)  # 1.5 line spacing
    para.paragraph_format.first_line_indent = Inches(0.3)
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic


def _add_run(para, text, size=12, bold=False, italic=False):
    run = para.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return run


# ─── Main Exporter ───────────────────────────────────────────────────────────

def create_kdp_book(book_id, filename=None):
    # Fetch from DB
    book = supabase.table("books").select("*").eq("id", book_id).execute().data[0]
    chapters = (
        supabase.table("chapters")
        .select("*")
        .eq("book_id", book_id)
        .order("chapter_number")
        .execute()
        .data
    )

    doc = Document()
    _set_page_size(doc)
    _add_page_number(doc)

    # ── Remove default Normal style spacing ───────────────────────────────
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    # ═════════════════════════════════════════════════════════════════════
    # 📄 TITLE PAGE
    # ═════════════════════════════════════════════════════════════════════
    doc.add_paragraph()  # vertical spacer
    doc.add_paragraph()

    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_para.paragraph_format.space_before = Pt(72)
    _add_run(title_para, book["title"].upper(), size=24, bold=True)

    subtitle_para = doc.add_paragraph()
    subtitle_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(subtitle_para, "\n\nA Novel", size=14, italic=True)

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════
    # © COPYRIGHT PAGE
    # ═════════════════════════════════════════════════════════════════════
    copy_para = doc.add_paragraph()
    copy_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    copy_para.paragraph_format.space_before = Pt(200)
    _add_run(copy_para, f"Copyright © 2025 by Author\n\n", size=10)

    rights_para = doc.add_paragraph()
    rights_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(
        rights_para,
        "All rights reserved. No part of this publication may be reproduced,\n"
        "distributed, or transmitted in any form or by any means without prior\n"
        "written permission of the publisher.",
        size=9,
        italic=True,
    )

    printed_para = doc.add_paragraph()
    printed_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(printed_para, "\nPrinted in the United States of America\nFirst Edition", size=9)

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════
    # 📑 TABLE OF CONTENTS
    # ═════════════════════════════════════════════════════════════════════
    toc_heading = doc.add_paragraph()
    toc_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(toc_heading, "TABLE OF CONTENTS", size=14, bold=True)
    toc_heading.paragraph_format.space_after = Pt(18)

    for ch in chapters:
        toc_entry = doc.add_paragraph()
        toc_entry.paragraph_format.first_line_indent = Inches(0)
        toc_entry.paragraph_format.space_after = Pt(4)
        _add_run(toc_entry, f"Chapter {ch['chapter_number']}", size=11)

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════
    # 📘 CHAPTERS
    # ═════════════════════════════════════════════════════════════════════
    for ch in chapters:
        # Chapter heading
        ch_heading = doc.add_paragraph()
        ch_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ch_heading.paragraph_format.space_before = Pt(36)
        ch_heading.paragraph_format.space_after = Pt(24)
        ch_heading.paragraph_format.first_line_indent = Inches(0)
        _add_run(ch_heading, f"Chapter {ch['chapter_number']}", size=16, bold=True)

        # Chapter body — split on newlines, skip blank lines
        paragraphs = [p.strip() for p in ch["content"].split("\n") if p.strip()]

        for i, p_text in enumerate(paragraphs):
            # Skip any leftover markdown artifacts
            if p_text.startswith("#") or p_text.startswith("**Chapter"):
                continue

            body_para = doc.add_paragraph()
            body_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            body_para.paragraph_format.space_after = Pt(0)
            body_para.paragraph_format.line_spacing = Pt(18)

            # No indent on first paragraph of chapter (standard book convention)
            if i == 0:
                body_para.paragraph_format.first_line_indent = Inches(0)
            else:
                body_para.paragraph_format.first_line_indent = Inches(0.3)

            _add_run(body_para, p_text, size=12)

        doc.add_page_break()

    # ─── Save ─────────────────────────────────────────────────────────────
    safe_name = filename or f"{book['title']}_KDP.docx"
    output_path = Path(tempfile.gettempdir()) / safe_name
    doc.save(str(output_path))

    return str(output_path)
