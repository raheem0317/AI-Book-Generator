import re
import time

from src.config.db import supabase
from src.services.aiService import generate_chapter, generate_summary

# Delay between API calls (seconds)
CHAPTER_DELAY = 1
MAX_RETRIES_PER_CHAPTER = 3


#backup function
def count_chapters(outline_text):
    chapters = re.findall(r"Chapter\s+\d+", outline_text)
    return len(chapters)


def _get_previous_summaries(chapters, up_to_chapter):
    """Build continuity context from ALL previously generated chapters, not just approved ones."""
    return "\n".join(
        item["summary"]
        for item in chapters
        if item.get("summary")
        and item["chapter_number"] < up_to_chapter
        and item["status"] in ("generated", "approved")
    )


def _generate_with_retries(book_title, outline_text, previous_summaries, chapter_number, notes=""):
    """Try to generate a chapter with multiple retries and exponential backoff."""
    for attempt in range(1, MAX_RETRIES_PER_CHAPTER + 1):
        content = generate_chapter(
            book_title,
            outline_text,
            previous_summaries,
            chapter_number,
            notes,
        )
        if content:
            return content
        wait = CHAPTER_DELAY * attempt
        print(f"  [Attempt {attempt}/{MAX_RETRIES_PER_CHAPTER} failed for Chapter {chapter_number}. "
              f"Retrying in {wait}s...]")
        time.sleep(wait)
    return None


#Fetches the specific book and its approved outline from Supabase using the book_id
#Extracts the text of the outline so the AI knows what to write about.
def run_full_book_generation(book_id):
    book = supabase.table("books").select("*").eq("id", book_id).execute().data[0]
    outline = supabase.table("outlines").select("*").eq("book_id", book_id).execute().data[0]
    outline_text = outline["content"]

    total_chapters = book.get("total_chapters", count_chapters(outline_text))
    print(f"Total chapters to generate: {total_chapters}")

    failed_chapters = []

    while True:
        chapters = supabase.table("chapters").select("*").eq("book_id", book_id).execute().data
        chapters = sorted(chapters, key=lambda item: item["chapter_number"])

        # ── Handle rejected chapters first ───────────────────────────
        for chapter in chapters:
            if chapter["status"] == "rejected":
                print(f"Regenerating rejected Chapter {chapter['chapter_number']} with notes...")

                previous_summaries = _get_previous_summaries(chapters, chapter["chapter_number"])
                chapter_notes = chapter.get("notes", "")

                content = _generate_with_retries(
                    book["title"], outline_text, previous_summaries,
                    chapter["chapter_number"], chapter_notes,
                )

                if not content:
                    print(f"Failed to regenerate Chapter {chapter['chapter_number']} after {MAX_RETRIES_PER_CHAPTER} attempts")
                    continue

                print("Generating summary...")
                summary = generate_summary(content)

                supabase.table("chapters").update(
                    {
                        "content": content,
                        "summary": summary,
                        "status": "generated",
                        "notes": "",
                    }
                ).eq("id", chapter["id"]).execute()

                print(f"Chapter {chapter['chapter_number']} regenerated")
                time.sleep(CHAPTER_DELAY)

        # ── Check if all chapters are done ────────────────────────────
        current_count = len(chapters)

        if current_count >= total_chapters:
            print(f"All {total_chapters} chapters generated. Stopping.")
            break

        # ── Generate next chapter ─────────────────────────────────────
        chapter_number = current_count + 1
        print(f"\nWriting Chapter {chapter_number}/{total_chapters}")

        # Update book progress in DB
        supabase.table("books").update({"notes": f"Writing Chapter {chapter_number}..."}).eq("id", book_id).execute()

        previous_summaries = _get_previous_summaries(chapters, chapter_number)

        content = _generate_with_retries(
            book["title"], outline_text, previous_summaries, chapter_number,
        )

        if not content:
            print(f"[Skipping Chapter {chapter_number} after {MAX_RETRIES_PER_CHAPTER} failed attempts]")
            failed_chapters.append(chapter_number)
            # Insert a placeholder so the loop progresses to the next chapter
            supabase.table("chapters").insert(
                {
                    "book_id": book_id,
                    "chapter_number": chapter_number,
                    "content": f"[GENERATION FAILED — Chapter {chapter_number} needs to be regenerated. Please reject this chapter to retry.]",
                    "summary": "",
                    "status": "generated",
                }
            ).execute()
            time.sleep(CHAPTER_DELAY)
            continue

        print("Generating summary...")
        summary = generate_summary(content)

        supabase.table("chapters").insert(
            {
                "book_id": book_id,
                "chapter_number": chapter_number,
                "content": content,
                "summary": summary,
                "status": "generated",
            }
        ).execute()

        print(f"Chapter {chapter_number}/{total_chapters} saved")
        time.sleep(CHAPTER_DELAY)

    if failed_chapters:
        print(f"\n[ {len(failed_chapters)} chapter(s) failed: {failed_chapters} ]")
        print("  These have placeholders — reject them in the dashboard to retry.")

    supabase.table("books").update({"status": "review_ready"}).eq("id", book_id).execute()
    print(f"\nBook generation completed! {total_chapters} chapters ready for review.")
