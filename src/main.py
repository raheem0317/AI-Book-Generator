import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipelines.chapter_pipeline import run_full_book_generation
from src.pipelines.outlinePipeline import run_outline_pipeline


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]

    if len(args) != 1:
        raise SystemExit("Usage: python -m src.main <book_id>")

    book_id = args[0]

    print("Starting outline generation...")
    run_outline_pipeline(book_id)

    print("Starting chapter generation...")
    run_full_book_generation(book_id)


if __name__ == "__main__":
    main()
