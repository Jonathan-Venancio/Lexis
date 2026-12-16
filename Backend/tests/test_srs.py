from app.srs import apply_grade


class FakeWord:
    def __init__(self, **values):
        self.interval_days = 0
        self.difficulty = 3
        self.ease = 2.5
        self.learning_step = 0
        self.relearning = False
        self.review_count = 0
        self.success_count = 0
        self.last_reviewed_at = None
        self.next_review_at = None
        self.status = "new"
        for key, value in values.items():
            setattr(self, key, value)


def test_good_from_new_stays_in_learning():
    word = apply_grade(FakeWord(), "good")
    assert word.interval_days == 0
    assert word.status == "learning"
    assert word.learning_step == 1
    assert word.last_grade == "good"
    assert word.success_count == 1


def test_two_goods_graduate_to_one_day():
    word = apply_grade(FakeWord(), "good")
    word = apply_grade(word, "good")
    assert word.interval_days == 1
    assert word.status == "review"
    assert word.relearning is False


def test_easy_from_new_graduates_to_four_days():
    word = apply_grade(FakeWord(), "easy")
    assert word.interval_days == 4
    assert word.status == "review"
    assert word.ease > 2.5


def test_again_stays_learning():
    word = apply_grade(FakeWord(), "again")
    assert word.interval_days == 0
    assert word.status == "learning"
    assert word.success_count == 0


def test_hard_on_a_one_day_review_does_not_jump_to_three():
    word = apply_grade(
        FakeWord(status="review", interval_days=1, ease=2.5, learning_step=0, relearning=False),
        "hard",
    )
    assert word.interval_days == 1
    assert word.status == "review"
    assert word.ease < 2.5


def test_good_on_a_one_day_review_goes_to_three():
    word = apply_grade(
        FakeWord(status="review", interval_days=1, ease=2.5, learning_step=0, relearning=False),
        "good",
    )
    assert word.interval_days == 3
    assert word.status == "review"


def test_again_on_review_enters_relearning():
    word = apply_grade(
        FakeWord(status="review", interval_days=14, ease=2.5, learning_step=0, relearning=False),
        "again",
    )
    assert word.relearning is True
    assert word.status == "learning"
    assert word.ease == 2.3
    word = apply_grade(word, "good")
    assert word.relearning is False
    assert word.interval_days == 1
    assert word.status == "review"
