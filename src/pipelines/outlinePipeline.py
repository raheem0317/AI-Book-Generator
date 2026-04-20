import uuid

from src.config.db import supabase
from src.services.aiService import generate_outline


def run_outline_pipeline(book_id):
    all_books_res = supabase.table("books").select("id, title").execute()
    print(f"Books in database: {len(all_books_res.data)}")

    if len(all_books_res.data) == 0:
        print("No books found. Creating a test book...")
        test_book = {
            "id": str(uuid.uuid4()),
            "title": "AI Revolution",
            "notes": "Impact of AI on jobs and society",
        }
        supabase.table("books").insert(test_book).execute()
        print(f"Test book created with ID: {test_book['id']}")
        book_id = test_book["id"]
    else:
        for book in all_books_res.data:
            print(f"  - ID: {book['id']} | Title: {book['title']}")

    print(f"\nSearching for book with ID: {book_id}")
    book_res = supabase.table("books").select("*").eq("id", book_id).execute()

    if not book_res.data:
        print("Book not found")
        return

    book = book_res.data[0]

    try:
        outline_res = supabase.table("outlines").select("*").eq("book_id", book_id).execute()

        if outline_res.data:
            outline = outline_res.data[0]

            if outline["status"] == "waiting_for_review":
                print("Already waiting for review. Stopping.")
                return
            if outline["status"] == "approved":
                print("Outline approved. Moving to chapters.")
                return
            if outline["status"] == "rejected":
                print("Outline rejected. Regenerating with notes...")
                editor_notes = outline.get("notes", "")
                try:
                    outline_text = generate_outline(book["title"], book["notes"], book.get("total_chapters", 10), editor_notes)
                except RuntimeError as exc:
                    print(f"Outline regeneration failed: {exc}")
                    return

                supabase.table("outlines").update(
                    {
                        "content": outline_text,
                        "status": "waiting_for_review",
                        "notes": "",
                    }
                ).eq("book_id", book_id).execute()

                print("Outline regenerated. Waiting for review.")
                return
    except Exception as exc:
        print(f"Outlines table not found or error: {exc}")
        print("Proceeding to generate outline...")

    print("Generating outline...")
    supabase.table("books").update({"notes": "Generating Book Outline..."}).eq("id", book_id).execute()
    try:
        outline_text = generate_outline(book["title"], book["notes"], book.get("total_chapters", 10))
    except RuntimeError as exc:
        print(f"Outline generation failed: {exc}")
        return

    try:
        supabase.table("outlines").upsert(
            {
                "book_id": book_id,
                "content": outline_text,
                "status": "waiting_for_review",
            }
        ).execute()

        print("Outline saved. Waiting for review.")
    except Exception as exc:
        print(f"Could not save outline to database: {exc}")
        print("Outline generated successfully (not saved to DB):")
        print(outline_text)
