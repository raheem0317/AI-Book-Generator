import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)

API_KEY = os.getenv("AI_API_KEY")
MODEL = "llama-3.1-8b-instant"
API_URL = "https://api.groq.com/openai/v1/chat/completions"


def _post_chat_completion(prompt, retries=1):
    if not API_KEY:
        raise ValueError("Missing environment variable: AI_API_KEY. Please check your .env file.")

    last_error = None

    for attempt in range(retries):
        try:
            response = requests.post(
                API_URL,
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(2 + attempt * 2)
                continue
            raise RuntimeError(f"API request failed: {exc}") from exc

        if "error" in data:
            last_error = RuntimeError(data["error"].get("message", "Unknown API error"))
            if attempt < retries - 1:
                time.sleep(2 + attempt * 2)
                continue
            raise last_error

        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"]

        last_error = RuntimeError(f"Unexpected API response: {data}")
        if attempt < retries - 1:
            time.sleep(2 + attempt * 2)
            continue

    if last_error is not None:
        raise last_error

    raise RuntimeError("API request failed for an unknown reason.")


def generate_outline(title, notes, chapter_count, editor_notes=""):
    prompt = f"""
Create a structured book outline with EXACTLY {chapter_count} chapters.

Title: {title}
Required Chapters: {chapter_count}
Notes: {notes}

Editor Feedback:
{editor_notes}

OUTPUT RULES:
- List exactly {chapter_count} chapters.
- Format: Chapter 1: [Title] - [Brief Summary], Chapter 2: ...
- Provide enough detail for each chapter so an author can write 1500 words from it.
- Follow feedback strictly if provided.
"""

    return _post_chat_completion(prompt)


def generate_chapter(title, outline, previous_summaries, chapter_number, chapter_notes="", retries=3):
    prompt = f"""You are a professional book author writing a premium manuscript for Amazon KDP publication.

Book Title: {title}

Book Outline:
{outline}

Previous Chapter Summaries (for continuity):
{previous_summaries}

Editor Feedback for Chapter {chapter_number}:
{chapter_notes}

WRITING RULES (follow strictly):
- LENGTH: Write at least 2000 - 2500 words (more than 3 full pages).
- STRUCTURE: Use clearly marked sub-headings using Markdown (e.g., ### Subheading Name).
- FORMAT: Start with the Chapter Title at the very top (e.g., Chapter {chapter_number}: Title Name).
- STYLE: Use clean, flowing, descriptive prose. Avoid bullet points.
- CONVENTIONS: First paragraph of each section should not be indented. Indent subsequent paragraphs with a single tab.
- NO AI PHRASES: Avoid "In conclusion", "Delve into", "In the heart of", etc.
- DEPTH: Provide rich descriptions, dialogue, and deep analysis/storytelling to ensure the chapter feels substantial and professional.

Now write Chapter {chapter_number} following these rules:"""

    try:
        return _post_chat_completion(prompt, retries=retries)
    except RuntimeError as exc:
        print(f"Chapter generation failed: {exc}")
        return None


def generate_summary(chapter_text):
    prompt = f"""
Summarize the following chapter in a concise way.

Focus on:
- Key ideas
- Important transitions
- Core message

Keep it short (5-7 lines max).

Chapter:
{chapter_text}
"""

    try:
        return _post_chat_completion(prompt)
    except RuntimeError as exc:
        print(f"Summary API error: {exc}")
        return "Summary unavailable due to API error."
