from sqlalchemy import select

from app.models import DeckWord, User, WordlistEntry
from app.wordlist import parse_wordlist_csv
from tests.test_api import TestingSession, client, sign_in

CSV = "Lemma,SFI Rank,SFI\nthe,2,1\nbe,1,1\nand,3,1\n"
DAY = {"X-Local-Date": "2026-12-12"}


def auth(email: str) -> dict[str, str]:
    return {**sign_in(email), **DAY}


def test_parser_keeps_the_word_and_the_rank_and_skips_the_header():
    rows = parse_wordlist_csv(CSV + "be,9,1\n")
    assert rows == [(1, "be", "be"), (2, "the", "the"), (3, "and", "and")]


def test_import_orders_by_rank_and_can_open_a_named_deck():
    headers = auth("list-import@example.com")
    created = client.post("/api/wordlist/import", headers=headers, json={"csv": CSV, "deckName": "Frequentes"})
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["deck"]["name"] == "Frequentes"
    assert body["deck"]["wordIds"] == []
    assert body["wordlist"]["total"] == 3
    assert body["wordlist"]["currentLemma"] == "be"
    assert body["wordlist"]["currentRank"] == 1
    assert body["wordlist"]["alreadyKnown"] is False
    assert body["wordlist"]["doneForToday"] is False

    empty = client.post("/api/wordlist/import", headers=headers, json={"csv": "so uma coluna"})
    assert empty.status_code == 422


def test_a_known_word_is_skipped_without_counting_and_the_next_one_can_be_learned():
    headers = auth("list-learn@example.com")
    client.patch("/api/profile", headers=headers, json={"dailyGoal": 1})
    known = client.post(
        "/api/words",
        headers=headers,
        json={"term": "be", "translation": "ser"},
    )
    assert known.status_code == 201, known.text
    imported = client.post("/api/wordlist/import", headers=headers, json={"csv": CSV, "deckName": "NGSL"})
    assert imported.status_code == 200, imported.text
    deck_id = imported.json()["deck"]["id"]
    current = client.get("/api/wordlist", headers=headers)
    assert current.json()["alreadyKnown"] is True
    assert current.json()["currentLemma"] == "be"

    refused = client.post("/api/wordlist/learn", headers=headers, json={"translation": "ser"})
    assert refused.status_code == 409
    skipped = client.post("/api/wordlist/skip", headers=headers)
    assert skipped.status_code == 200, skipped.text
    assert skipped.json()["wordId"] == known.json()["id"]
    assert skipped.json()["wordlist"]["currentLemma"] == "the"
    assert skipped.json()["wordlist"]["addedToday"] == 0
    assert skipped.json()["wordlist"]["doneForToday"] is False

    learned = client.post("/api/wordlist/learn", headers=headers, json={"translation": "o"})
    assert learned.status_code == 200, learned.text
    assert learned.json()["word"]["term"] == "the"
    assert learned.json()["word"]["translation"] == "o"
    assert learned.json()["wordlist"]["addedToday"] == 1
    assert learned.json()["wordlist"]["doneForToday"] is True
    assert learned.json()["wordlist"]["currentLemma"] is None

    blocked = client.post("/api/wordlist/learn", headers=headers, json={"translation": "e"})
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "wordlist-done"

    db = TestingSession()
    user = db.scalar(select(User).where(User.email == "list-learn@example.com"))
    assert user is not None
    assert user.last_study_on is not None
    linked_ids = set(db.scalars(select(DeckWord.word_id).where(DeckWord.deck_id == deck_id)))
    assert linked_ids == {known.json()["id"], learned.json()["word"]["id"]}
    be = db.scalar(select(WordlistEntry).where(WordlistEntry.user_id == user.id, WordlistEntry.lemma_key == "be"))
    assert be is not None
    assert be.status == "skipped"
    db.close()

    tomorrow = {**headers, "X-Local-Date": "2026-12-13"}
    again = client.get("/api/wordlist", headers=tomorrow)
    assert again.json()["doneForToday"] is False
    assert again.json()["addedToday"] == 0
    assert again.json()["currentLemma"] == "and"


def test_import_without_a_deck_name_leaves_the_words_in_the_main_vocabulary_only():
    headers = auth("list-nodeck@example.com")
    created = client.post("/api/wordlist/import", headers=headers, json={"csv": "and,1,1\n"})
    assert created.status_code == 200, created.text
    assert created.json()["deck"] is None
    assert created.json()["wordlist"]["deckId"] is None
    learned = client.post("/api/wordlist/learn", headers=headers, json={"translation": "e"})
    assert learned.status_code == 200, learned.text
    db = TestingSession()
    assert db.scalar(select(DeckWord).where(DeckWord.word_id == learned.json()["word"]["id"])) is None
    db.close()
