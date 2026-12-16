"""Anki-style SM-2. Kept in step with Frontend/src/lib/srs.ts."""

from datetime import datetime, timedelta, timezone

MINUTE = 60
DAY = 24 * 60 * MINUTE

LEARNING_STEPS = (1 * MINUTE, 10 * MINUTE)
RELEARNING_STEPS = (10 * MINUTE,)
STARTING_EASE = 2.5
MIN_EASE = 1.3
MAX_EASE = 6.0
HARD_FACTOR = 1.2
EASY_BONUS = 1.3
GRADUATING_INTERVAL = 1
EASY_INTERVAL = 4
MIN_INTERVAL = 1
MAX_INTERVAL = 36500
AGAIN_EASE_PENALTY = 0.20
HARD_EASE_PENALTY = 0.15
EASY_EASE_BONUS = 0.15


def clamp_ease(ease: float) -> float:
    return min(MAX_EASE, max(MIN_EASE, ease))


def round_interval(value: float) -> int:
    return min(MAX_INTERVAL, max(MIN_INTERVAL, int(value + 0.5)))


def status_for(days: int, learning: bool) -> str:
    if learning:
        return "learning"
    if days >= 30:
        return "mastered"
    return "review"


def difficulty_from_ease(ease: float) -> float:
    return min(5.0, max(1.0, round(8.5 - ease * 2.2, 1)))


def is_learning(word) -> bool:
    return bool(getattr(word, "relearning", False)) or word.status in ("new", "learning")


def schedule(word, grade: str) -> tuple[int, int, str, float, int, bool]:
    ease = float(getattr(word, "ease", None) or STARTING_EASE)
    step = int(getattr(word, "learning_step", 0) or 0)
    relearning = bool(getattr(word, "relearning", False))
    interval = int(word.interval_days or 0)

    if is_learning(word):
        steps = RELEARNING_STEPS if relearning else LEARNING_STEPS
        step = max(0, min(step, len(steps) - 1))

        if grade == "again":
            return 0 if not relearning else max(interval, MIN_INTERVAL), steps[0], "learning", ease, 0, relearning

        if grade == "hard":
            current = steps[step]
            nxt = steps[step + 1] if step + 1 < len(steps) else current * 2
            return interval if relearning else 0, (current + nxt) // 2, "learning", ease, step, relearning

        if grade == "good":
            if step + 1 < len(steps):
                return interval if relearning else 0, steps[step + 1], "learning", ease, step + 1, relearning
            days = round_interval(interval) if relearning else GRADUATING_INTERVAL
            return days, days * DAY, status_for(days, False), ease, 0, False

        ease = clamp_ease(ease + EASY_EASE_BONUS)
        days = max(EASY_INTERVAL, interval if relearning else 0)
        days = round_interval(days)
        return days, days * DAY, status_for(days, False), ease, 0, False

    interval = max(interval, MIN_INTERVAL)

    if grade == "again":
        ease = clamp_ease(ease - AGAIN_EASE_PENALTY)
        lapse = round_interval(interval * 0)
        return lapse, RELEARNING_STEPS[0], "learning", ease, 0, True

    if grade == "hard":
        ease = clamp_ease(ease - HARD_EASE_PENALTY)
        days = round_interval(interval * HARD_FACTOR)
        return days, days * DAY, status_for(days, False), ease, 0, False

    if grade == "good":
        days = max(interval + 1, round_interval(interval * ease))
        return days, days * DAY, status_for(days, False), ease, 0, False

    ease = clamp_ease(ease + EASY_EASE_BONUS)
    days = max(interval + 1, round_interval(interval * ease * EASY_BONUS))
    return days, days * DAY, status_for(days, False), ease, 0, False


def apply_grade(word, grade: str, now: datetime | None = None):
    moment = now or datetime.now(timezone.utc)
    interval_days, delay, status, ease, learning_step, relearning = schedule(word, grade)
    word.ease = ease
    word.learning_step = learning_step
    word.relearning = relearning
    word.difficulty = difficulty_from_ease(ease)
    word.review_count += 1
    if grade in ("good", "easy"):
        word.success_count += 1
    word.last_reviewed_at = moment
    word.next_review_at = moment + timedelta(seconds=delay)
    word.interval_days = interval_days
    word.status = status
    word.last_grade = grade
    return word
