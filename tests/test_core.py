import random
from datetime import datetime, timedelta

from jlpt_vocab.core import Progress, VocabSession, Word

WORDS = [Word(id=str(i), kanji=f"語{i}", kana=f"ご{i}", meaning=f"meaning {i}")
         for i in range(5)]


def make_session():
    return VocabSession(WORDS, Progress(), rng=random.Random(42))


def test_mastered_never_repeats():
    s = make_session()
    seen = set()
    for _ in range(5):
        w = s.next_word()
        assert w.id not in seen
        seen.add(w.id)
        s.answer("mastered")
    assert s.next_word() is None


def test_not_yet_reviews_after_delay_without_blocking():
    s = make_session()
    t0 = datetime(2026, 12, 14, 12, 0)
    first = s.next_word(now=t0)
    s.answer("not_yet", now=t0)
    # Immediately after: a new word, not the failed one.
    nxt = s.next_word(now=t0 + timedelta(minutes=10))
    assert nxt.id != first.id
    s.answer("mastered", now=t0 + timedelta(minutes=10))
    # After the review delay the failed word comes back first.
    review = s.next_word(now=t0 + timedelta(minutes=46))
    assert review.id == first.id


def test_skipped_excluded():
    s = make_session()
    w = s.next_word()
    s.answer("skipped")
    for _ in range(4):
        assert s.next_word().id != w.id
        s.answer("mastered")
