import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.services.aiService import generate_outline


def main():
    try:
        result = generate_outline(
            "AI Revolution",
            "Impact of AI on jobs and society",
        )
    except RuntimeError as exc:
        print(f"Outline generation failed: {exc}")
        return

    print(result)


if __name__ == "__main__":
    main()
