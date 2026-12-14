import sqlite3
import zipfile

from jlpt_vocab.apkg import import_apkg


def make_apkg(path):
    db = path.parent / "collection.anki2"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE notes (id INTEGER, flds TEXT, tags TEXT)")
    conn.execute(
        "INSERT INTO notes VALUES (?, ?, ?)",
        (1, "予報\x1fよほう\x1f預報\x1f天気予報\x1f天氣預報", "JLPT::N3"),
    )
    conn.execute(
        "INSERT INTO notes VALUES (?, ?, ?)",
        (2, "政府\x1fせいふ\x1f政府\x1f\x1f", "JLPT::N2"),
    )
    conn.commit()
    conn.close()
    with zipfile.ZipFile(path, "w") as zf:
        zf.write(db, "collection.anki2")
    return path


def test_import_apkg(tmp_path=None):
    import tempfile
    from pathlib import Path
    tmp = Path(tempfile.mkdtemp())
    words = import_apkg(make_apkg(tmp / "deck.apkg"))
    assert len(words) == 2
    assert words[0].kanji == "予報"
    assert words[0].kana == "よほう"
    assert words[0].level == "N3"
    assert words[1].meaning == "政府"
