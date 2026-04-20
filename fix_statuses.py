import sys
sys.path.insert(0, "d:/AI Tasks/Auomated Book Generation/ai-book-generator")
from src.config.db import supabase

# Move all 'completed' books to 'review_ready' so user can review them
res = supabase.table("books").update({"status": "review_ready"}).eq("status", "completed").execute()
print(f"Moved {len(res.data)} completed books to review_ready")

# Also move any books stuck in 'generating' that already have chapters
gen = supabase.table("books").select("*").eq("status", "generating").execute().data
for b in gen:
    chs = supabase.table("chapters").select("id").eq("book_id", b["id"]).execute().data
    if chs:
        supabase.table("books").update({"status": "review_ready"}).eq("id", b["id"]).execute()
        print(f'Moved "{b["title"]}" ({len(chs)} chapters) to review_ready')
    else:
        print(f'"{b["title"]}" still generating (no chapters yet)')
