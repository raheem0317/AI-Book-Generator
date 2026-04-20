import subprocess
import sys
from pathlib import Path

import streamlit as st

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.db import supabase
from src.pdf_generator import generate_pdf
from src.kdp_exporter import create_kdp_book

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def render_dashboard():
    st.set_page_config(page_title="AI Book Generator", page_icon="📚", layout="wide")
    st.title("📚 AI Book Generator Dashboard")

    # ─── CREATE NEW BOOK ─────────────────────────────────────────────
    st.header("🆕 Create New Book")

    col_input1, col_input2 = st.columns([3, 1])
    title_input = col_input1.text_input("Book Title")
    pages_input = col_input2.number_input("Number of Pages", min_value=10, max_value=500)

    if st.button("🚀 Generate Book"):
        if title_input and pages_input:
            total_pages = int(pages_input)
            chapters = max(3, total_pages // 4)

            res = supabase.table("books").insert(
                {
                    "title": title_input,
                    "notes": "",
                    "total_pages": total_pages,
                    "total_chapters": chapters,
                    "status": "generating",
                }
            ).execute()

            if not res.data:
                st.error("Book creation failed.")
                st.stop()

            book_id = str(res.data[0]["id"])

            st.success(f"✅ Book '{title_input}' created with {chapters} chapters! Generation started...")
            
            # Create a logs directory if it doesn't exist
            log_dir = PROJECT_ROOT / "logs"
            log_dir.mkdir(exist_ok=True)
            log_file = log_dir / f"book_{book_id}.log"
            
            with open(log_file, "w") as f:
                subprocess.Popen(
                    [sys.executable, "-m", "src.main", book_id],
                    cwd=PROJECT_ROOT,
                    stdout=f,
                    stderr=f,
                )

    st.divider()

    # ─── BOOKS IN PROGRESS (Generating) ──────────────────────────────
    st.header("⏳ Books Being Generated")

    generating_books = (
        supabase.table("books")
        .select("*")
        .eq("status", "generating")
        .execute()
        .data
    )

    if generating_books:
        for book in generating_books:
            with st.container(border=True):
                col_name, col_info = st.columns([3, 1])
                col_name.subheader(f"📖 {book['title']}")
                col_info.metric("Chapters", book["total_chapters"])
                progress_text = book.get("notes", "Initializing...")
                st.info(f"⏳ {progress_text} Refresh to see latest chapters.")
    else:
        st.caption("No books currently being generated.")

    st.divider()

    # ─── BOOKS READY FOR REVIEW ──────────────────────────────────────
    st.header("📝 Books Ready for Review")

    review_books = (
        supabase.table("books")
        .select("*")
        .eq("status", "review_ready")
        .execute()
        .data
    )

    if not review_books:
        st.caption("No books waiting for review.")
    else:
        for book in review_books:
            book_id = book["id"]

            with st.container(border=True):
                st.subheader(f"📖 {book['title']}")
                st.caption(f"Pages: {book.get('total_pages', 'N/A')} | Chapters: {book['total_chapters']}")

                # --- Outline ---
                outline_data = (
                    supabase.table("outlines")
                    .select("*")
                    .eq("book_id", book_id)
                    .execute()
                    .data
                )

                if outline_data:
                    outline = outline_data[0]
                    with st.expander("📋 View Outline", expanded=False):
                        st.text_area(
                            "Outline Content",
                            outline["content"],
                            height=300,
                            key=f"outline_{book_id}",
                        )

                # --- Chapters ---
                chapters = (
                    supabase.table("chapters")
                    .select("*")
                    .eq("book_id", book_id)
                    .order("chapter_number")
                    .execute()
                    .data
                )

                if chapters:
                    st.write(f"**{len(chapters)} Chapters Generated:**")

                    all_approved = True
                    for chapter in chapters:
                        status_icon = {
                            "generated": "🟡",
                            "approved": "✅",
                            "rejected": "❌",
                        }.get(chapter["status"], "⬜")

                        with st.expander(
                            f"{status_icon} Chapter {chapter['chapter_number']} — {chapter['status'].upper()}",
                            expanded=(chapter["status"] != "approved"),
                        ):
                            st.write(chapter["content"])

                            if chapter["status"] != "approved":
                                all_approved = False

                                chapter_notes = st.text_area(
                                    f"Notes for Chapter {chapter['chapter_number']}",
                                    key=f"notes_{chapter['id']}",
                                    placeholder="Add feedback or notes here...",
                                )

                                col_a, col_r = st.columns(2)

                                if col_a.button(
                                    f"✅ Approve Chapter {chapter['chapter_number']}",
                                    key=f"approve_{chapter['id']}",
                                ):
                                    supabase.table("chapters").update(
                                        {"status": "approved"}
                                    ).eq("id", chapter["id"]).execute()
                                    st.success(f"Chapter {chapter['chapter_number']} approved!")
                                    st.rerun()

                                if col_r.button(
                                    f"❌ Reject Chapter {chapter['chapter_number']}",
                                    key=f"reject_{chapter['id']}",
                                ):
                                    supabase.table("chapters").update(
                                        {
                                            "status": "rejected",
                                            "notes": chapter_notes,
                                        }
                                    ).eq("id", chapter["id"]).execute()
                                    st.warning(f"Chapter {chapter['chapter_number']} rejected with notes.")
                                    st.rerun()
                            else:
                                st.success("This chapter is approved.")

                    # --- Approve Entire Book ---
                    st.divider()
                    if all_approved:
                        st.success("🎉 All chapters are approved!")
                        if st.button(
                            f"✅ Approve & Complete Book: {book['title']}",
                            key=f"complete_{book_id}",
                            type="primary",
                        ):
                            supabase.table("books").update(
                                {"status": "completed"}
                            ).eq("id", book_id).execute()
                            st.balloons()
                            st.success(f"'{book['title']}' is now completed and available for download!")
                            st.rerun()
                    else:
                        approved_count = sum(1 for c in chapters if c["status"] == "approved")
                        st.progress(
                            approved_count / len(chapters),
                            text=f"Review progress: {approved_count}/{len(chapters)} chapters approved",
                        )
                else:
                    st.warning("Chapters are still being generated...")

    st.divider()

    # ─── APPROVED / COMPLETED BOOKS ──────────────────────────────────
    st.header("✅ Completed Books")

    approved_books = (
        supabase.table("books")
        .select("*")
        .eq("status", "completed")
        .execute()
        .data
    )

    if not approved_books:
        st.caption("No completed books yet. Create and approve a book first.")
    else:
        for book in approved_books:
            with st.container(border=True):
                col_title, col_pdf, col_kdp = st.columns([3, 1, 1])
                col_title.subheader(f"📗 {book['title']}")
                col_title.caption(f"Chapters: {book['total_chapters']}")

                # ── PDF Download ──────────────────────────────────────
                if col_pdf.button(f"📄 PDF", key=f"dl_{book['id']}"):
                    with st.spinner(f"Generating PDF..."):
                        file = generate_pdf(book["id"], f"{book['title']}.pdf")
                    with open(file, "rb") as f:
                        st.download_button(
                            label=f"⬇ Download PDF",
                            data=f,
                            file_name=f"{book['title']}.pdf",
                            mime="application/pdf",
                            key=f"pdf_{book['id']}",
                        )

                # ── KDP DOCX Download ─────────────────────────────────
                if col_kdp.button(f"📦 KDP DOCX", key=f"kdp_{book['id']}"):
                    with st.spinner(f"Building KDP manuscript..."):
                        kdp_file = create_kdp_book(book["id"], f"{book['title']}_KDP.docx")
                    with open(kdp_file, "rb") as f:
                        st.download_button(
                            label=f"⬇ Download KDP DOCX",
                            data=f,
                            file_name=f"{book['title']}_KDP.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            key=f"kdp_dl_{book['id']}",
                        )


if __name__ == "__main__":
    render_dashboard()
