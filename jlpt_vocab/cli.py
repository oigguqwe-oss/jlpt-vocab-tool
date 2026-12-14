"""Command line interface.

Usage:
    python -m jlpt_vocab.cli next   --words words.csv --progress progress.json
    python -m jlpt_vocab.cli answer mastered --words words.csv --progress progress.json
"""
from __future__ import annotations

import argparse
import sys

from .core import Progress, VocabSession, format_word, load_words


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jlpt-vocab")
    parser.add_argument("--words", help="vocabulary .csv/.json")
    parser.add_argument("--progress", default="progress.json")
    sub = parser.add_subparsers(dest="cmd", required=True)
    imp = sub.add_parser("import-apkg", help="convert your own .apkg deck to JSON")
    imp.add_argument("apkg")
    imp.add_argument("--out", default="words.json")
    sub.add_parser("next")
    ans = sub.add_parser("answer")
    ans.add_argument("result", choices=["mastered", "not_yet", "skipped"])
    sub.add_parser("stats")
    args = parser.parse_args(argv)

    if args.cmd == "import-apkg":
        from pathlib import Path

        from .apkg import import_apkg, words_to_json
        imported = import_apkg(args.apkg)
        Path(args.out).write_text(words_to_json(imported), encoding="utf-8")
        print(f"Imported {len(imported)} words -> {args.out}")
        return 0

    if not args.words:
        parser.error("--words is required for this command")
    words = load_words(args.words)
    progress = Progress.load(args.progress)
    session = VocabSession(words, progress)

    if args.cmd == "next":
        word = session.next_word()
        if word is None:
            print("All words done. 🎉")
            return 0
        print(format_word(word))
    elif args.cmd == "answer":
        session.answer(args.result)
        print(f"Recorded: {args.result} "
              f"({len(progress.mastered)}/{len(words)} mastered)")
    elif args.cmd == "stats":
        print(f"mastered {len(progress.mastered)} / {len(words)}, "
              f"skipped {len(progress.skipped)}, "
              f"in review {len(progress.review_queue)}")
    progress.save(args.progress)
    return 0


if __name__ == "__main__":
    sys.exit(main())
