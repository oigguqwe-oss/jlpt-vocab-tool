"""Core logic: word loading, progress tracking, review scheduling.

The tool is deck-agnostic: bring your own vocabulary file (CSV or JSON).
No third-party deck data is bundled.
"""
from __future__ import annotations

import csv
import json
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class Word:
    id: str
    kanji: str
    kana: str
    meaning: str
    level: str = ""
    example: str = ""
    example_translation: str = ""


def load_words(path: str | Path) -> list[Word]:
    """Load words from a .csv or .json file.

    CSV columns / JSON keys: id, kanji, kana, meaning, level,
    example, example_translation. Only kanji/kana/meaning are required;
    id falls back to the row index.
    """
    p = Path(path)
    if p.suffix == ".json":
        rows = json.loads(p.read_text(encoding="utf-8"))
    elif p.suffix == ".csv":
        with p.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        raise ValueError(f"Unsupported file type: {p.suffix} (use .csv or .json)")
    words = []
    for i, r in enumerate(rows):
        words.append(Word(
            id=str(r.get("id") or i),
            kanji=r.get("kanji", ""),
            kana=r.get("kana", ""),
            meaning=r.get("meaning", ""),
            level=r.get("level", ""),
            example=r.get("example", ""),
            example_translation=r.get("example_translation", ""),
        ))
    return words


@dataclass
class Progress:
    mastered: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    current: str | None = None
    review_queue: list[dict] = field(default_factory=list)  # {id, due_at}
    history: list[dict] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "Progress":
        p = Path(path)
        if not p.exists():
            return cls()
        return cls(**json.loads(p.read_text(encoding="utf-8")))

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.__dict__, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


class VocabSession:
    """One-word-at-a-time push session with a non-blocking review queue.

    Rules (from daily use):
    - Answering "mastered" / "not yet" / "skip" always moves on to the
      next word; a failed word never blocks progress.
    - "Not yet" words re-enter after `review_after` (default 45 minutes),
      interleaved ahead of new words once due.
    - Mastered and skipped words never repeat as new words.
    """

    def __init__(self, words: list[Word], progress: Progress,
                 review_after: timedelta = timedelta(minutes=45),
                 rng: random.Random | None = None):
        self.words = {w.id: w for w in words}
        self.progress = progress
        self.review_after = review_after
        self.rng = rng or random.Random()

    def next_word(self, now: datetime | None = None) -> Word | None:
        now = now or datetime.now()
        due = [q for q in self.progress.review_queue
               if datetime.fromisoformat(q["due_at"]) <= now]
        if due:
            item = due[0]
            self.progress.review_queue.remove(item)
            word = self.words[item["id"]]
        else:
            excluded = (set(self.progress.mastered) | set(self.progress.skipped)
                        | {q["id"] for q in self.progress.review_queue})
            pool = [w for w in self.words.values() if w.id not in excluded]
            if not pool:
                return None
            word = self.rng.choice(pool)
        self.progress.current = word.id
        self.progress.history.append(
            {"id": word.id, "status": "sent", "at": now.isoformat()})
        return word

    def answer(self, result: str, now: datetime | None = None) -> None:
        """result: 'mastered' | 'not_yet' | 'skipped'"""
        now = now or datetime.now()
        cur = self.progress.current
        if cur is None:
            raise ValueError("No current word to answer")
        if result == "mastered":
            if cur not in self.progress.mastered:
                self.progress.mastered.append(cur)
        elif result == "skipped":
            if cur not in self.progress.skipped:
                self.progress.skipped.append(cur)
        elif result == "not_yet":
            self.progress.review_queue.append(
                {"id": cur, "due_at": (now + self.review_after).isoformat()})
        else:
            raise ValueError(f"Unknown result: {result}")
        self.progress.history.append(
            {"id": cur, "status": result, "at": now.isoformat()})
        self.progress.current = None


def format_word(word: Word) -> str:
    lines = [f"{word.kanji}（{word.kana}）" + (f" [{word.level}]" if word.level else ""),
             word.meaning]
    if word.example:
        lines.append(word.example)
    if word.example_translation:
        lines.append(word.example_translation)
    return "\n".join(lines)
