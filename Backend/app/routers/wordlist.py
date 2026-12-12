from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Deck, DeckWord, User, Word, WordlistEntry
from app.routers.decks import to_out
from app.routers.words import new_id
from app.schemas import (
    WordlistImportIn,
    WordlistImportOut,
    WordlistLearnIn,
    WordlistLearnOut,
    WordlistOut,
    WordlistSkipOut,
)
from app.security import get_current_user
from app.streak import local_today, record_study
from app.wordlist import parse_wordlist_csv

router = APIRouter(prefix="/api/wordlist", tags=["wordlist"])


def added_today(user: User, today: date) -> int:
    if user.wordlist_added_on != today:
        return 0
    return user.wordlist_added_count


def linked_deck(db: Session, user: User) -> Deck | None:
    if not user.wordlist_deck_id:
        return None
    deck = db.get(Deck, user.wordlist_deck_id)
    if deck is None or deck.user_id != user.id:
        user.wordlist_deck_id = None
        return None
    return deck


def place_in_deck(db: Session, deck: Deck | None, word_id: str) -> None:
    if deck is None:
        return
    already = db.scalar(select(DeckWord.word_id).where(DeckWord.deck_id == deck.id, DeckWord.word_id == word_id))
    if already is not None:
        return
    last = db.scalar(select(func.max(DeckWord.position)).where(DeckWord.deck_id == deck.id))
    db.add(DeckWord(deck_id=deck.id, word_id=word_id, position=(last or 0) + 1))


def next_pending(db: Session, user_id: str) -> WordlistEntry | None:
    return db.scalar(
        select(WordlistEntry)
        .where(WordlistEntry.user_id == user_id, WordlistEntry.status == "pending")
        .order_by(WordlistEntry.position)
        .limit(1)
    )


def snapshot(db: Session, user: User, today: date) -> WordlistOut:
    total = db.scalar(select(func.count()).select_from(WordlistEntry).where(WordlistEntry.user_id == user.id)) or 0
    pending = (
        db.scalar(
            select(func.count())
            .select_from(WordlistEntry)
            .where(WordlistEntry.user_id == user.id, WordlistEntry.status == "pending")
        )
        or 0
    )
    done = total > 0 and added_today(user, today) >= user.daily_goal
    deck = linked_deck(db, user)
    current = None if done or pending == 0 else next_pending(db, user.id)
    known = False
    if current is not None:
        known = (
            db.scalar(select(Word.id).where(Word.user_id == user.id, Word.term_key == current.lemma_key)) is not None
        )
    return WordlistOut(
        imported=total > 0,
        total=total,
        pending=pending,
        added_today=added_today(user, today),
        goal=user.daily_goal,
        done_for_today=done,
        deck_id=deck.id if deck else None,
        deck_name=deck.name if deck else None,
        current_lemma=current.lemma if current else None,
        current_rank=current.position if current else None,
        already_known=known,
    )


def require_open_entry(db: Session, user: User, today: date) -> WordlistEntry:
    if added_today(user, today) >= user.daily_goal and (
        db.scalar(select(func.count()).select_from(WordlistEntry).where(WordlistEntry.user_id == user.id)) or 0
    ) > 0:
        raise HTTPException(status_code=409, detail="wordlist-done")
    entry = next_pending(db, user.id)
    if entry is None:
        raise HTTPException(status_code=409, detail="wordlist-finished")
    return entry


@router.get("", response_model=WordlistOut)
def read_wordlist(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> WordlistOut:
    body = snapshot(db, user, today)
    db.commit()
    return body


@router.post("/import", response_model=WordlistImportOut)
def import_wordlist(
    payload: WordlistImportIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> WordlistImportOut:
    try:
        rows = parse_wordlist_csv(payload.csv)
    except ValueError:
        raise HTTPException(status_code=422, detail="wordlist-empty") from None
    deck_name = (payload.deck_name or "").strip()
    if len(deck_name) > 200:
        raise HTTPException(status_code=422, detail="Deck name is too long")
    db.execute(delete(WordlistEntry).where(WordlistEntry.user_id == user.id))
    now = datetime.now(timezone.utc)
    deck = None
    if deck_name:
        deck = Deck(id=new_id("deck"), user_id=user.id, name=deck_name, created_at=now)
        db.add(deck)
        user.wordlist_deck_id = deck.id
    else:
        user.wordlist_deck_id = None
    db.add_all(
        [
            WordlistEntry(
                id=new_id("wl"),
                user_id=user.id,
                position=rank,
                lemma=lemma,
                lemma_key=key,
                status="pending",
            )
            for rank, lemma, key in rows
        ]
    )
    db.commit()
    db.refresh(user)
    return WordlistImportOut(wordlist=snapshot(db, user, today), deck=to_out(deck) if deck else None)


@router.post("/learn", response_model=WordlistLearnOut)
def learn_word(
    payload: WordlistLearnIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> WordlistLearnOut:
    translation = payload.translation.strip()
    if not translation:
        raise HTTPException(status_code=422, detail="Translation is required")
    entry = require_open_entry(db, user, today)
    existing = db.scalar(select(Word).where(Word.user_id == user.id, Word.term_key == entry.lemma_key))
    if existing is not None:
        raise HTTPException(status_code=409, detail="wordlist-known")
    deck = linked_deck(db, user)
    now = datetime.now(timezone.utc)
    word = Word(
        id=new_id("w"),
        user_id=user.id,
        term=entry.lemma,
        term_key=entry.lemma_key,
        translation=translation,
        definition=payload.definition.strip(),
        example=payload.example.strip(),
        notes=None,
        part_of_speech=None,
        status="new",
        created_at=now,
        difficulty=3,
        review_count=0,
        success_count=0,
        last_reviewed_at=None,
        next_review_at=now,
        interval_days=0,
    )
    db.add(word)
    db.flush()
    place_in_deck(db, deck, word.id)
    entry.status = "added"
    if user.wordlist_added_on != today:
        user.wordlist_added_on = today
        user.wordlist_added_count = 1
    else:
        user.wordlist_added_count += 1
    record_study(user, today)
    db.commit()
    db.refresh(word)
    db.refresh(user)
    return WordlistLearnOut(wordlist=snapshot(db, user, today), word=word)


@router.post("/skip", response_model=WordlistSkipOut)
def skip_known_word(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> WordlistSkipOut:
    entry = require_open_entry(db, user, today)
    existing_id = db.scalar(select(Word.id).where(Word.user_id == user.id, Word.term_key == entry.lemma_key))
    if existing_id is None:
        raise HTTPException(status_code=422, detail="wordlist-not-known")
    place_in_deck(db, linked_deck(db, user), existing_id)
    entry.status = "skipped"
    db.commit()
    db.refresh(user)
    return WordlistSkipOut(wordlist=snapshot(db, user, today), word_id=existing_id)
