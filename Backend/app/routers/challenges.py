from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.challenges import allowed_checkin, view_for
from app.database import get_db
from app.models import Challenge, ChallengeCheckin, ChallengeStage, User
from app.routers.words import blank_to_none, new_id
from app.schemas import ChallengeOut, ChallengeStageOut, ChallengeUpdate, ChallengeWrite, CheckinIn, ChallengeDayOut
from app.security import get_current_user
from app.streak import local_today

router = APIRouter(prefix="/api/challenges", tags=["challenges"])


def challenge_query(db: Session, user_id: str):
    return (
        select(Challenge)
        .where(Challenge.user_id == user_id)
        .options(selectinload(Challenge.stages), selectinload(Challenge.checkins))
        .order_by(Challenge.created_at.desc())
    )


def get_challenge_or_404(db: Session, challenge_id: str, user_id: str) -> Challenge:
    challenge = db.scalar(
        select(Challenge)
        .where(Challenge.id == challenge_id)
        .options(selectinload(Challenge.stages), selectinload(Challenge.checkins))
    )
    if challenge is None or challenge.user_id != user_id:
        raise HTTPException(status_code=404, detail="Challenge not found")
    return challenge


def parse_stages(payload_stages: list) -> list[tuple[str, int, str]]:
    if not payload_stages:
        raise HTTPException(status_code=422, detail="At least one stage is required")
    if len(payload_stages) > 12:
        raise HTTPException(status_code=422, detail="A challenge can have at most 12 stages")
    parsed: list[tuple[str, int, str]] = []
    for item in payload_stages:
        title = item.title.strip()
        instructions = item.instructions.strip()
        if not title:
            raise HTTPException(status_code=422, detail="Each stage needs a title")
        if not instructions:
            raise HTTPException(status_code=422, detail="Each stage needs instructions")
        parsed.append((title, item.duration_days, instructions))
    return parsed


def replace_stages(db: Session, challenge: Challenge, stages: list[tuple[str, int, str]]) -> None:
    for current in list(challenge.stages):
        db.delete(current)
    db.flush()
    challenge.stages = [
        ChallengeStage(
            id=new_id("stg"),
            challenge_id=challenge.id,
            position=index,
            title=title,
            duration_days=days,
            instructions=instructions,
        )
        for index, (title, days, instructions) in enumerate(stages)
    ]


def to_out(challenge: Challenge, today: date) -> ChallengeOut:
    view = view_for(challenge, today)
    return ChallengeOut(
        id=challenge.id,
        title=challenge.title,
        description=challenge.description,
        start_on=challenge.start_on,
        created_at=challenge.created_at,
        status=view.status,
        today_done=view.today_done,
        current_stage_id=view.current_stage_id,
        stages=[
            ChallengeStageOut(
                id=item.id,
                position=item.position,
                title=item.title,
                duration_days=item.duration_days,
                instructions=item.instructions,
                start_on=item.start_on,
                end_on=item.end_on,
                extra_days=item.extra_days,
                done_days=item.done_days,
            )
            for item in view.stages
        ],
        days=[ChallengeDayOut(date=entry.day, stage_id=entry.stage_id, status=entry.status) for entry in view.days],
        checkins=sorted(item.day_on for item in challenge.checkins),
    )


@router.get("", response_model=list[ChallengeOut])
def list_challenges(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> list[ChallengeOut]:
    return [to_out(item, today) for item in db.scalars(challenge_query(db, user.id))]


@router.post("", response_model=ChallengeOut, status_code=201)
def create_challenge(
    payload: ChallengeWrite,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> ChallengeOut:
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title is required")
    stages = parse_stages(payload.stages)
    start = payload.start_on or today
    challenge = Challenge(
        id=new_id("ch"),
        user_id=user.id,
        title=title,
        description=blank_to_none(payload.description),
        start_on=start,
        created_at=datetime.now(timezone.utc),
    )
    db.add(challenge)
    db.flush()
    replace_stages(db, challenge, stages)
    db.commit()
    return to_out(get_challenge_or_404(db, challenge.id, user.id), today)


@router.get("/{challenge_id}", response_model=ChallengeOut)
def read_challenge(
    challenge_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> ChallengeOut:
    return to_out(get_challenge_or_404(db, challenge_id, user.id), today)


@router.patch("/{challenge_id}", response_model=ChallengeOut)
def update_challenge(
    challenge_id: str,
    payload: ChallengeUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> ChallengeOut:
    challenge = get_challenge_or_404(db, challenge_id, user.id)
    data = payload.model_dump(exclude_unset=True)
    if "title" in data:
        title = (data["title"] or "").strip()
        if not title:
            raise HTTPException(status_code=422, detail="Title is required")
        challenge.title = title
    if "description" in data:
        challenge.description = blank_to_none(data["description"])
    if "start_on" in data and data["start_on"] is not None:
        challenge.start_on = data["start_on"]
    if payload.stages is not None:
        replace_stages(db, challenge, parse_stages(payload.stages))
    db.commit()
    return to_out(get_challenge_or_404(db, challenge.id, user.id), today)


@router.delete("/{challenge_id}", status_code=204)
def delete_challenge(
    challenge_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    challenge = get_challenge_or_404(db, challenge_id, user.id)
    db.delete(challenge)
    db.commit()


@router.post("/{challenge_id}/checkins", response_model=ChallengeOut)
def add_checkin(
    challenge_id: str,
    payload: CheckinIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> ChallengeOut:
    challenge = get_challenge_or_404(db, challenge_id, user.id)
    day = payload.day or today
    view = view_for(challenge, today)
    if not allowed_checkin(view, day, today):
        raise HTTPException(status_code=422, detail="This day cannot be marked")
    if any(item.day_on == day for item in challenge.checkins):
        return to_out(challenge, today)
    db.add(
        ChallengeCheckin(
            id=new_id("cin"),
            challenge_id=challenge.id,
            day_on=day,
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    return to_out(get_challenge_or_404(db, challenge.id, user.id), today)


@router.delete("/{challenge_id}/checkins/{day}", response_model=ChallengeOut)
def remove_checkin(
    challenge_id: str,
    day: date,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    today: date = Depends(local_today),
) -> ChallengeOut:
    challenge = get_challenge_or_404(db, challenge_id, user.id)
    found = next((item for item in challenge.checkins if item.day_on == day), None)
    if found is None:
        raise HTTPException(status_code=404, detail="Check-in not found")
    db.delete(found)
    db.commit()
    return to_out(get_challenge_or_404(db, challenge.id, user.id), today)
