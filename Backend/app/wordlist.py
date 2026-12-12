import csv
from io import StringIO

from app.routers.words import normalize_term


def parse_wordlist_csv(text: str) -> list[tuple[int, str, str]]:
    best: dict[str, tuple[int, str]] = {}
    for raw in csv.reader(StringIO(text)):
        if len(raw) < 2:
            continue
        lemma = raw[0].strip().lstrip("\ufeff")
        rank_text = raw[1].strip()
        if not lemma or not rank_text.isdigit():
            continue
        rank = int(rank_text)
        if rank <= 0 or rank > 100_000 or len(lemma) > 200:
            continue
        key = normalize_term(lemma)
        if not key:
            continue
        current = best.get(key)
        if current is None or rank < current[0]:
            best[key] = (rank, lemma)
    ordered = sorted(best.items(), key=lambda item: item[1][0])
    rows: list[tuple[int, str, str]] = []
    used_ranks: set[int] = set()
    for key, (rank, lemma) in ordered:
        if rank in used_ranks:
            continue
        used_ranks.add(rank)
        rows.append((rank, lemma, key))
    if not rows:
        raise ValueError("empty wordlist")
    return rows
