import sys
import tempfile
import re
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, PageBreak
from reportlab.lib.units import inch

from src.config.db import supabase

def generate_pdf(book_id, filename="book.pdf"):
    book = supabase.table("books").select("*").eq("id", book_id).execute().data[0]
    chapters = (
        supabase.table("chapters")
        .select("*")
        .eq("book_id", book_id)
        .order("chapter_number")
        .execute()
        .data
    )

    output_path = Path(tempfile.gettempdir()) / filename
    
    # Setup document with professional margins
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )

    styles = getSampleStyleSheet()
    
    # Custom Book Styles
    title_style = ParagraphStyle(
        'BookTitle',
        parent=styles['Title'],
        fontSize=36,
        spaceAfter=50,
        alignment=TA_CENTER
    )
    
    chapter_style = ParagraphStyle(
        'ChapterHeader',
        parent=styles['Heading1'],
        fontSize=24,
        spaceBefore=30,
        spaceAfter=20,
        alignment=TA_CENTER
    )
    
    subheading_style = ParagraphStyle(
        'SubHeading',
        parent=styles['Heading3'],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'BookBody',
        parent=styles['Normal'],
        fontSize=12,
        leading=16,
        alignment=TA_JUSTIFY,
        firstLineIndent=20
    )

    story = []

    # 1. ─── TITLE PAGE ──────────────────────────────────────────────
    story.append(Spacer(1, 2 * inch))
    story.append(Paragraph(book["title"].upper(), title_style))
    story.append(Spacer(1, 0.5 * inch))
    story.append(Paragraph("A Professional AI Generated Manuscript", styles['Normal']))
    story.append(PageBreak())

    # 2. ─── TABLE OF CONTENTS ───────────────────────────────────────
    story.append(Paragraph("TABLE OF CONTENTS", chapter_style))
    story.append(Spacer(1, 20))
    for chapter in chapters:
        # Extract title from first line or use default
        first_line = chapter['content'].split('\n')[0].strip()
        ch_title = first_line if "Chapter" in first_line else f"Chapter {chapter['chapter_number']}"
        story.append(Paragraph(ch_title, styles['Normal']))
    story.append(PageBreak())

    # 3. ─── CHAPTERS ────────────────────────────────────────────────
    for chapter in chapters:
        lines = chapter['content'].split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                story.append(Spacer(1, 12))
                continue
                
            # Detect Markdown Headings
            if line.startswith('Chapter') and ':' in line:
                story.append(Paragraph(line, chapter_style))
            elif line.startswith('###'):
                clean_h = line.replace('###', '').strip()
                story.append(Paragraph(clean_h, subheading_style))
            elif line.startswith('##'):
                clean_h = line.replace('##', '').strip()
                story.append(Paragraph(clean_h, subheading_style))
            else:
                # Normal paragraph with HTML-style line breaks preserved
                para = line.replace('\n', '<br/>')
                story.append(Paragraph(para, body_style))
                
        story.append(PageBreak())

    doc.build(story)
    return str(output_path)
