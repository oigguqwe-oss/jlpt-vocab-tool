"""Import vocabulary from an Anki .apkg deck you own.

An .apkg file is a zip containing a SQLite database
(collection.anki2 / collection.anki21). Notes store their fields
joined by the unit-separator character. Field order depends on the
deck's note type, so the mapping is configurable; the defaults match
common JLPT decks (kanji, kana/reading, meaning, ...).
"""
from __future__ import annotations

import json
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from .core import Word

# Default field indices for common JLPT note types. Override per deck.
DEFAULT_FIELD_MAP = {
    "kanji": 0,
    "kana": 1,
    "meaning": 2,
    "example": 3,
    "example_translation": 4,
}


def _open_collection(apkg_path: Path) -> sqlite3.Connection:
    with zipfile.ZipFile(apkg_path) as zf:
        names = zf.namelist()
        db_name = next(
            (n for n in ("collection.anki21", "collection.anki2")
             if n in names),
            None,
        )
        if db_name is None:
            raise ValueError("No collection.anki2/anki21 found in .apkg")
        data = zf.read(db_name)
    tmp = tempfile.NamedTemporaryFile(suffix=".anki2", delete=False)
    tmp.write(data)
    tmp.close()
    return sqlite3.connect(tmp.name)


def import_apkg(path: str | Path,
                field_map: dict[str, int] | None = None) -> list[Word]:
    """Read all notes from an .apkg and map them to Word objects."""
    fmap = {**DEFAULT_FIELD_MAP, **(field_map or {})}
    conn = _open_collection(Path(path))
    try:
        rows = conn.execute("SELECT id, flds, tags FROM notes").fetchall()
    finally:
        conn.close()
    words = []
    for note_id, flds, tags in rows:
        fields = flds.split("\x1f")

        def get(key: str) -> str:
            idx = fmap.get(key, -1)
            return fields[idx].strip() if 0 <= idx < len(fields) else ""

        kanji, kana, meaning = get("kanji"), get("kana"), get("meaning")
        if not (kanji or kana):
            continue
        level = ""
        for tag in (tags or "").split():
            for lv in ("N1", "N2", "N3", "N4", "N5"):
                if lv in tag:
                    level = lv
        words.append(Word(
            id=str(note_id), kanji=kanji, kana=kana, meaning=meaning,
            level=level, example=get("example"),
            example_translation=get("example_translation"),
        ))
    return words


def words_to_json(words: list[Word]) -> str:
    return json.dumps([w.__dict__ for w in words],
                      ensure_ascii=False, indent=2)
