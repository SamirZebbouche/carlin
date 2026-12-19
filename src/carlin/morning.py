"""The regression gate: the morning exam adopts the night, or rejects it (spec section 8, F6).

An adopted night becomes the state in place. A rejected night leaves the previous state in place, and is kept
in the logs with its reason. Every night, adopted or rejected, is logged with the mentor's exam scores, when
the mentor could judge it, and the game exam's score, when levels are kept for it.
"""

import json
from datetime import datetime
from typing import assert_never

from carlin.exam import ExamResult, Failed, Passed
from carlin.life_folder import LifeFolder
from carlin.night import Slept
from carlin.versions import Moment, State, Versions


def log_night(folder: LifeFolder, at: datetime, result: ExamResult, candidate_version: int) -> None:
    match result:
        case Passed():
            outcome, reason = "adopted", ""
        case Failed(reason=why):
            outcome, reason = "rejected", why
        case unexpected:
            assert_never(unexpected)
    report = result.report
    record = {
        "at": at.isoformat(),
        "outcome": outcome,
        "reason": reason,
        "candidate": candidate_version,
        "mentor_exam": None
        if report is None
        else {"in_place": vars(report.in_place), "candidate": vars(report.candidate)},
        "game_exam": None if report is None or report.game_exam is None else vars(report.game_exam),
    }
    with (folder.logs / "nights.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")


def close_night(
    folder: LifeFolder, versions: Versions, slept: Slept, result: ExamResult, at: datetime
) -> State:
    """Adopt the night if it passed its exam, keep the previous state otherwise; log it either way."""
    log_night(folder, at, result, slept.candidate.version)
    in_place = versions.current()
    match result:
        case Passed():
            adopted = State(
                adapters=slept.candidate, journal=slept.journal, dream_journal=in_place.dream_journal
            )
            versions.adopt(adopted, Moment.NIGHT)
            return adopted
        case Failed():
            return in_place
