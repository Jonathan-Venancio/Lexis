from datetime import date, datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_serializer


def to_camel(name: str) -> str:
    head, *tail = name.split("_")
    return head + "".join(part.capitalize() for part in tail)


def as_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class APIModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class WordOut(APIModel):
    id: str
    term: str
    translation: str
    definition: str
    example: str
    notes: str | None = None
    part_of_speech: str | None = None
    status: str
    last_grade: str | None = None
    created_at: datetime
    difficulty: float
    ease: float
    learning_step: int
    relearning: bool
    review_count: int
    success_count: int
    last_reviewed_at: datetime | None = None
    next_review_at: datetime
    interval_days: int

    @field_serializer("created_at", "last_reviewed_at", "next_review_at")
    def _iso(self, value: datetime | None) -> str | None:
        return as_iso(value)


class WordCreate(APIModel):
    term: str
    translation: str
    definition: str = ""
    example: str = ""
    notes: str | None = None
    part_of_speech: str | None = None


class WordUpdate(APIModel):
    term: str | None = None
    translation: str | None = None
    definition: str | None = None
    example: str | None = None
    notes: str | None = None
    part_of_speech: str | None = None


class GradeIn(APIModel):
    grade: str = Field(pattern="^(again|hard|good|easy)$")


class SentenceOut(APIModel):
    id: str
    text: str
    translation: str | None = None
    notes: str | None = None
    created_at: datetime

    @field_serializer("created_at")
    def _iso(self, value: datetime | None) -> str | None:
        return as_iso(value)


class SentenceWrite(APIModel):
    text: str
    translation: str | None = None
    notes: str | None = None


class SentenceUpdate(APIModel):
    text: str | None = None
    translation: str | None = None
    notes: str | None = None


class SongOut(APIModel):
    id: str
    title: str
    artist: str
    album: str | None = None
    url: str | None = None
    lyrics: str
    my_translation: str
    reference_translation: str
    created_at: datetime
    updated_at: datetime

    @field_serializer("created_at", "updated_at")
    def _iso(self, value: datetime | None) -> str | None:
        return as_iso(value)


class SongWrite(APIModel):
    title: str
    artist: str
    album: str | None = None
    url: str | None = None
    lyrics: str = ""
    my_translation: str = ""
    reference_translation: str = ""


class SongUpdate(APIModel):
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    url: str | None = None
    lyrics: str | None = None
    my_translation: str | None = None
    reference_translation: str | None = None


class DeckOut(APIModel):
    id: str
    name: str
    word_ids: list[str]
    created_at: datetime

    @field_serializer("created_at")
    def _iso(self, value: datetime | None) -> str | None:
        return as_iso(value)


class DeckCreate(APIModel):
    name: str
    word_ids: list[str] = []


class DeckWordsIn(APIModel):
    word_ids: list[str]


class ProfileOut(APIModel):
    name: str
    email: str
    daily_goal: int
    streak_days: int
    email_reminders: bool
    reminder_time: str
    reminder_late_time: str | None = None
    reminders_ready: bool
    push_ready: bool
    push_public_key: str = ""


class AuthIn(APIModel):
    email: str
    password: str
    name: str | None = None


class AuthUser(APIModel):
    email: str
    name: str


class AuthOut(APIModel):
    token: str
    user: AuthUser


class PushSubscriptionIn(APIModel):
    endpoint: str = Field(min_length=12, max_length=2000)
    p256dh: str = Field(min_length=8, max_length=255)
    auth: str = Field(min_length=8, max_length=255)


class PushEndpointIn(APIModel):
    endpoint: str = Field(min_length=12, max_length=2000)


class ProfileUpdate(APIModel):
    name: str | None = None
    daily_goal: int | None = Field(default=None, ge=1, le=50)
    email_reminders: bool | None = None
    reminder_time: str | None = None
    reminder_late_time: str | None = None


class ChallengeStageIn(APIModel):
    title: str
    duration_days: int = Field(ge=1, le=365)
    instructions: str = ""


class ChallengeWrite(APIModel):
    title: str
    description: str | None = None
    start_on: date | None = None
    stages: list[ChallengeStageIn]


class ChallengeUpdate(APIModel):
    title: str | None = None
    description: str | None = None
    start_on: date | None = None
    stages: list[ChallengeStageIn] | None = None


class CheckinIn(APIModel):
    day: date | None = None


class ChallengeStageOut(APIModel):
    id: str
    position: int
    title: str
    duration_days: int
    instructions: str
    start_on: date
    end_on: date
    extra_days: int
    done_days: int


class ChallengeDayOut(APIModel):
    date: date
    stage_id: str
    status: str


class ChallengeOut(APIModel):
    id: str
    title: str
    description: str | None = None
    start_on: date
    created_at: datetime
    status: str
    today_done: bool
    current_stage_id: str | None = None
    stages: list[ChallengeStageOut]
    days: list[ChallengeDayOut]
    checkins: list[date]

    @field_serializer("created_at")
    def _iso(self, value: datetime | None) -> str | None:
        return as_iso(value)


class WordlistOut(APIModel):
    imported: bool
    total: int
    pending: int
    added_today: int
    goal: int
    done_for_today: bool
    deck_id: str | None = None
    deck_name: str | None = None
    current_lemma: str | None = None
    current_rank: int | None = None
    already_known: bool = False


class WordlistImportIn(APIModel):
    csv: str = Field(min_length=1, max_length=2_000_000)
    deck_name: str | None = None


class WordlistLearnIn(APIModel):
    translation: str
    definition: str = ""
    example: str = ""


class WordlistImportOut(APIModel):
    wordlist: WordlistOut
    deck: DeckOut | None = None


class WordlistLearnOut(APIModel):
    wordlist: WordlistOut
    word: WordOut


class WordlistSkipOut(APIModel):
    wordlist: WordlistOut
    word_id: str


class BootstrapOut(APIModel):
    words: list[WordOut]
    sentences: list[SentenceOut]
    songs: list[SongOut]
    decks: list[DeckOut]
    challenges: list[ChallengeOut]
    profile: ProfileOut
