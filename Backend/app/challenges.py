from dataclasses import dataclass
from datetime import date, timedelta

from app.models import Challenge, ChallengeStage


@dataclass(frozen=True)
class StageSlice:
    id: str
    position: int
    title: str
    duration_days: int
    instructions: str
    start_on: date
    end_on: date
    extra_days: int
    done_days: int


@dataclass(frozen=True)
class DayEntry:
    day: date
    stage_id: str
    status: str


@dataclass(frozen=True)
class ChallengeView:
    days: list[DayEntry]
    stages: list[StageSlice]
    status: str
    today_done: bool
    current_stage_id: str | None


def _stage_days(entries: list[DayEntry], stage_id: str) -> list[DayEntry]:
    return [entry for entry in entries if entry.stage_id == stage_id]


def build_schedule(start_on: date, stages: list[ChallengeStage], checkins: set[date], today: date) -> list[DayEntry]:
    days: list[DayEntry] = []
    cursor = start_on
    ordered = sorted(stages, key=lambda stage: stage.position)
    for stage in ordered:
        collected = 0
        while collected < stage.duration_days:
            if cursor > today:
                remaining = stage.duration_days - collected
                for offset in range(remaining):
                    days.append(DayEntry(cursor + timedelta(days=offset), stage.id, "upcoming"))
                cursor += timedelta(days=remaining)
                break
            if cursor in checkins:
                days.append(DayEntry(cursor, stage.id, "done"))
                collected += 1
                cursor += timedelta(days=1)
                continue
            if cursor == today:
                days.append(DayEntry(cursor, stage.id, "today"))
                leftover = stage.duration_days - collected - 1
                for offset in range(1, leftover + 1):
                    days.append(DayEntry(cursor + timedelta(days=offset), stage.id, "upcoming"))
                cursor += timedelta(days=leftover + 1)
                break
            days.append(DayEntry(cursor, stage.id, "missed"))
            cursor += timedelta(days=1)
    return days


def summarize(start_on: date, stages: list[ChallengeStage], days: list[DayEntry], today: date) -> ChallengeView:
    slices: list[StageSlice] = []
    for stage in sorted(stages, key=lambda item: item.position):
        owned = _stage_days(days, stage.id)
        if not owned:
            continue
        done = sum(1 for entry in owned if entry.status == "done")
        extras = sum(1 for entry in owned if entry.status == "missed")
        slices.append(
            StageSlice(
                id=stage.id,
                position=stage.position,
                title=stage.title,
                duration_days=stage.duration_days,
                instructions=stage.instructions,
                start_on=owned[0].day,
                end_on=owned[-1].day,
                extra_days=extras,
                done_days=done,
            )
        )
    pending = next((entry for entry in days if entry.status == "today"), None)
    completed = bool(slices) and all(item.done_days >= item.duration_days for item in slices) and pending is None
    if not slices:
        status = "active"
    elif completed:
        status = "completed"
    elif today < start_on:
        status = "scheduled"
    else:
        status = "active"
    return ChallengeView(
        days=days,
        stages=slices,
        status=status,
        today_done=pending is None if status == "active" else True,
        current_stage_id=pending.stage_id if pending else None,
    )


def view_for(challenge: Challenge, today: date) -> ChallengeView:
    checkins = {item.day_on for item in challenge.checkins}
    days = build_schedule(challenge.start_on, list(challenge.stages), checkins, today)
    return summarize(challenge.start_on, list(challenge.stages), days, today)


def allowed_checkin(view: ChallengeView, day: date, today: date) -> bool:
    if day > today:
        return False
    return any(entry.day == day and entry.status in {"done", "missed", "today"} for entry in view.days)


def pending_today(challenge: Challenge, today: date) -> bool:
    return not view_for(challenge, today).today_done
