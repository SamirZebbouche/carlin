import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from carlin.adapters import Adapters
from carlin.exam import ExamReport, Failed, Passed, Scores
from carlin.game_exam import GameScores
from carlin.journal import Journal, Label, Memory
from carlin.life_folder import LifeFolder, open_life_folder
from carlin.morning import close_night
from carlin.night import Slept
from carlin.versions import Moment, State, Versions

MORNING = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
REPORT = ExamReport(in_place=Scores(1.0, 1.0), candidate=Scores(0.6, 1.0), answers=(), excerpts=())
DREAMS = Journal((Memory("a dream", Label.SURPRISE, 0.4, lived_at=MORNING, came_back_at=MORNING),))
IN_PLACE = State(adapters=Adapters(1, ("old",)), dream_journal=DREAMS)
SLEPT = Slept(
    journal=Journal((Memory("replayed", Label.TONE, 0.9, lived_at=MORNING, came_back_at=MORNING),)),
    traces=("a trace",),
    candidate=Adapters(2, ("old", "new")),
)


def life(tmp_path: Path) -> tuple[LifeFolder, Versions]:
    folder = open_life_folder(tmp_path / "life")
    versions = Versions(folder)
    versions.adopt(IN_PLACE, Moment.DAY)
    return folder, versions


def logged(folder: LifeFolder) -> list[dict[str, object]]:
    lines = (folder.logs / "nights.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_a_night_that_passed_its_exam_is_adopted(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    state = close_night(folder, versions, SLEPT, Passed(REPORT), MORNING)
    assert state == State(adapters=SLEPT.candidate, journal=SLEPT.journal, dream_journal=DREAMS)
    assert versions.current() == state
    assert logged(folder)[0]["outcome"] == "adopted"


def test_a_rejected_night_leaves_the_previous_state_in_place(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    state = close_night(folder, versions, SLEPT, Failed(REPORT, "character regressed"), MORNING)
    assert state == IN_PLACE
    assert versions.current() == IN_PLACE
    assert versions.current_number() == 1


def test_a_rejected_night_is_kept_in_the_logs_with_its_reason(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    close_night(folder, versions, SLEPT, Failed(REPORT, "character regressed"), MORNING)
    (record,) = logged(folder)
    assert record["outcome"] == "rejected"
    assert record["reason"] == "character regressed"
    assert record["candidate"] == 2
    assert record["mentor_exam"] == {
        "in_place": {"knowledge": 1.0, "character": 1.0},
        "candidate": {"knowledge": 0.6, "character": 1.0},
    }


def test_every_night_is_logged(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    close_night(folder, versions, SLEPT, Failed(REPORT, "held back by the judge: curt"), MORNING)
    close_night(folder, versions, SLEPT, Passed(REPORT), MORNING)
    assert [record["outcome"] for record in logged(folder)] == ["rejected", "adopted"]


def test_an_adopted_night_can_be_rolled_back(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    close_night(folder, versions, SLEPT, Passed(REPORT), MORNING)
    assert versions.roll_back_last_night() == IN_PLACE


def test_a_night_nobody_could_judge_is_rejected_and_logged_without_scores(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    reason = "nobody could judge the exam: no agreement for judge.example"
    assert close_night(folder, versions, SLEPT, Failed(None, reason), MORNING) == IN_PLACE
    (record,) = logged(folder)
    assert record["reason"] == reason
    assert record["mentor_exam"] is None


def test_the_nights_log_holds_the_game_exam_score(tmp_path: Path) -> None:
    folder, versions = life(tmp_path)
    report = replace(REPORT, game_exam=GameScores(in_place=0.75, candidate=0.5))
    close_night(folder, versions, SLEPT, Failed(report, "game exam dropped beyond twice the noise"), MORNING)
    (record,) = logged(folder)
    assert record["game_exam"] == {"in_place": 0.75, "candidate": 0.5}
