from datetime import date, datetime, timezone

from datetime import timedelta

from app.challenges import build_schedule, summarize
from app.models import Challenge, ChallengeStage, User
from app.reminders import run_reminders
from tests.test_api import PASSWORD, TestingSession, client
from tests.test_reminders import local, prepare, silence_others


class FakeStage:
    def __init__(self, stage_id: str, duration: int, position: int = 0):
        self.id = stage_id
        self.duration_days = duration
        self.position = position
        self.title = stage_id
        self.instructions = "do it"


def test_a_missed_day_pushes_the_stage_and_the_next_one():
    stages = [FakeStage("a", 15, 0), FakeStage("b", 30, 1)]
    start = date(2026, 12, 1)
    today = date(2026, 12, 16)
    checkins = {start + timedelta(days=offset) for offset in range(16)}
    checkins.remove(date(2026, 12, 3))
    days = build_schedule(start, stages, checkins, today)
    view = summarize(start, stages, days, today)
    first = view.stages[0]
    second = view.stages[1]
    assert first.end_on == date(2026, 12, 16)
    assert first.extra_days == 1
    assert second.start_on == date(2026, 12, 17)


def test_today_without_a_checkin_does_not_extend_yet():
    stages = [FakeStage("a", 5)]
    start = date(2026, 12, 1)
    today = date(2026, 12, 3)
    checkins = {date(2026, 12, 1), date(2026, 12, 2)}
    days = build_schedule(start, stages, checkins, today)
    view = summarize(start, stages, days, today)
    assert view.stages[0].end_on == date(2026, 12, 5)
    assert view.today_done is False
    assert any(entry.day == today and entry.status == "today" for entry in days)


def payload(title="90 dias"):
    return {
        "title": title,
        "startOn": "2026-12-01",
        "stages": [
            {"title": "Vocabulário", "durationDays": 2, "instructions": "Cinco palavras novas."},
            {"title": "Fala", "durationDays": 2, "instructions": "Um minuto em voz alta."},
        ],
    }


def test_challenge_stays_on_the_owner_and_extends_after_a_miss():
    token = client.post(
        "/api/auth/register",
        json={"email": "challenge-owner@example.com", "password": PASSWORD, "name": "Lia"},
    )
    owner = {"Authorization": f"Bearer {token.json()['token']}", "X-Local-Date": "2026-12-01"}
    created = client.post("/api/challenges", headers=owner, json=payload())
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["stages"][0]["endOn"] == "2026-12-02"
    assert body["stages"][1]["startOn"] == "2026-12-03"

    challenge_id = body["id"]
    marked = client.post(f"/api/challenges/{challenge_id}/checkins", headers=owner, json={"day": "2026-12-01"})
    assert marked.status_code == 200
    later = {**owner, "X-Local-Date": "2026-12-03"}
    skipped = client.get(f"/api/challenges/{challenge_id}", headers=later)
    assert skipped.status_code == 200
    assert skipped.json()["stages"][0]["endOn"] == "2026-12-03"
    assert skipped.json()["stages"][0]["extraDays"] == 1
    assert skipped.json()["stages"][1]["startOn"] == "2026-12-04"

    other = client.post("/api/auth/register", json={"email": "challenge-other@example.com", "password": PASSWORD, "name": "Bia"})
    stranger = {"Authorization": f"Bearer {other.json()['token']}"}
    assert client.get(f"/api/challenges/{challenge_id}", headers=stranger).status_code == 404
    assert client.get("/api/bootstrap", headers=stranger).json()["challenges"] == []


def test_challenge_reminder_still_fires_after_a_study_day():
    user_id = prepare("challenge-remind@example.com", studied=datetime(2026, 12, 9).date(), streak=4)
    db = TestingSession()
    user = db.get(User, user_id)
    assert user is not None
    challenge = Challenge(
        id="ch_test0001",
        user_id=user.id,
        title="Vocabulário",
        start_on=date(2026, 12, 9),
        created_at=datetime(2026, 12, 9, tzinfo=timezone.utc),
    )
    db.add(challenge)
    db.flush()
    db.add(
        ChallengeStage(
            id="stg_test0001",
            challenge_id=challenge.id,
            position=0,
            title="Palavras",
            duration_days=5,
            instructions="Cinco palavras novas.",
        )
    )
    db.commit()
    silence_others("challenge-remind@example.com")
    sent: list[str] = []
    assert run_reminders(db, now=local(2026, 12, 9, 19, 10), send=lambda _to, subject, _body: sent.append(subject)) == 1
    assert any("Vocabulário" in item for item in sent)
    db.close()
