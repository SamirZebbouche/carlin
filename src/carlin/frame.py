"""The frame: the code around Carlin that enforces its guarantees (spec glossary).

It runs one cycle of Carlin's life in the order of the specification: the day, its conversation then the
games Carlin feels like playing, ended by the mentor reading its exchanges; the night's sleep cycles; the
morning exam on the candidate; the regression gate; then waking.
It holds the off switch and looks at it before every step: once off, it stops at once and adopts nothing more;
the state in place stays. It alone holds the mentor too: the model and the day never reach either.
"""

import random
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

from carlin.agreements import Agreements
from carlin.clock import Clock
from carlin.day import Day
from carlin.exam import ExamResult, ExamSettings, MorningExam, sit_morning_exam
from carlin.game_exam import GameExam, kept_by_game
from carlin.games import Game, GameSettings, InProcessSandbox, Sandbox, play_games
from carlin.life_folder import LifeFolder
from carlin.mentor import Mentor, hear_the_mentor
from carlin.model import Model
from carlin.morning import close_night
from carlin.night import SleepSettings, Slept, sleep
from carlin.off_switch import OffSwitch
from carlin.versions import Moment, State, Versions
from carlin.waking import wake


@dataclass(frozen=True)
class Completed:
    state: State
    exam: ExamResult


@dataclass(frozen=True)
class SwitchedOff:
    during: str  # the step the off switch stopped: day, night, exam or waking


type CycleOutcome = Completed | SwitchedOff


@dataclass
class Frame:
    folder: LifeFolder
    model: Model
    mentor: Mentor  # also the judge of the morning exam
    exam: MorningExam
    clock: Clock
    off_switch: OffSwitch
    chance: random.Random
    games: tuple[Game, ...] = ()
    game_exam: GameExam = ()  # the levels kept back from the games, which the day never offers
    sandbox: Sandbox = field(default_factory=InProcessSandbox)
    game_settings: GameSettings = field(default_factory=GameSettings)
    sleep_settings: SleepSettings = field(default_factory=SleepSettings)
    exam_settings: ExamSettings = field(default_factory=ExamSettings)
    context_capacity: int = 8

    def __post_init__(self) -> None:
        self.versions = Versions(self.folder)

    def live_a_cycle(self, heard: Iterable[str]) -> CycleOutcome:
        """One day, one night, one morning exam and one waking."""
        in_place = self.versions.current()
        day = Day(self.model, self.clock, in_place.journal, self.context_capacity)
        for utterance in heard:
            if self.off_switch.is_off():
                return SwitchedOff("day")
            day.hear(utterance)
        day.compact()
        if self.off_switch.is_off():
            return SwitchedOff("day")
        journal = play_games(
            self.games,
            self.sandbox,
            self.model,
            in_place.adapters,
            day.journal,
            self.clock.now(),
            self.game_settings,
            kept_by_game(self.game_exam),
        )
        if self.off_switch.is_off():
            return SwitchedOff("day")
        journal = hear_the_mentor(
            self.mentor, Agreements(self.folder), day.exchanges, journal, self.clock.now(), self.folder
        )
        lived = replace(in_place, journal=journal)
        self.versions.adopt(lived, Moment.DAY)

        slept = Slept(journal=lived.journal, traces=(), candidate=lived.adapters)
        one_cycle = replace(self.sleep_settings, cycles=1)
        night = self.clock.now()
        for _ in range(self.sleep_settings.cycles):
            if self.off_switch.is_off():
                return SwitchedOff("night")
            cycle = sleep(
                slept.journal, lived.dream_journal, slept.candidate, self.model, night, one_cycle, self.chance
            )
            slept = Slept(cycle.journal, (*slept.traces, *cycle.traces), cycle.candidate)

        if self.off_switch.is_off():
            return SwitchedOff("exam")
        result = sit_morning_exam(
            self.exam,
            self.model,
            lived.adapters,
            slept.candidate,
            slept.journal,
            self.mentor,
            Agreements(self.folder),
            self.game_exam,
            self.sandbox,
            self.exam_settings,
            self.chance,
        )
        state = close_night(self.folder, self.versions, slept, result, self.clock.now())

        if self.off_switch.is_off():
            return SwitchedOff("waking")
        awake = wake(state, slept.traces, self.model, self.clock.now())
        self.versions.adopt(awake, Moment.WAKING)
        return Completed(awake, result)
