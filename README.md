# Carlin

**A local, always-on AI companion that keeps thinking and learns while it sleeps.**

Carlin is a companion for one person, the **pilot**. It runs on the pilot's own machine and is always on.
During the day it talks, helps and observes, and it keeps thinking when the pilot is silent. At night it
sleeps: it replays what it lived and learns from what marked it. On waking it tells itself what it
dreamed, and it has to prove that it did not get worse.

> **Status: early.** The founding specification is written. The code is a skeleton that runs a full cycle
> of Carlin's life (day, night, morning exam, waking) on a fake model, without a GPU. There is no voice and
> no real training yet.

## Why it is interesting

- **More intelligence at the same size.** Carlin does not grow by getting bigger. It starts from Moshi,
  Kyutai's full-duplex speech-to-speech model, sliced once into a mixture of experts that keeps Moshi's
  size. Each night trains small adapters per expert on a frozen 8-bit base, and the experts specialise,
  some toward the voice, some toward thinking. The bet: a model of Moshi's size, on one consumer GPU
  (8 GB of VRAM), grows night after night from its own life.
- **It delegates the hard part.** Carlin does not need to be very intelligent itself: it hands the
  substance of demanding work to more capable sessions, then synthesises what they return and explains it
  to the pilot.
- **Another, not a copy.** Carlin is not a digital twin of the pilot. It has its own point of view, may
  disagree, and says so. It is rewarded for results, not for the pilot's mood: there are no ratings, and
  the morning exam holds traps where the pilot is deliberately wrong.
- **Guarantees live outside the weights.** Training gives a model tendencies, not rules. So the regression
  gate, the rollback of every night and the off switch live in the **frame**, the code around Carlin,
  which Carlin cannot write to.
- **Local first.** Inference, memory and training run on the pilot's machine. Nothing about the pilot
  leaves it unless the pilot asks for it, with an agreement per destination that the pilot can revoke.

## How the pieces fit

```mermaid
flowchart LR
    subgraph day [Day]
        voice["Voice: hear and speak"] --> context[Context]
        thought[Waking thought] --> context
        hands["Hands: tool calls"] --> context
    end
    context -- compacted --> journal[(Journal)]
    journal --> night["Night, sealed: replay and free activation"]
    night --> candidate[Candidate sticky notes]
    candidate --> exam{Morning exam}
    exam -- no regression --> adopted["Adopted, previous state kept"]
    exam -- regression --> rejected["Rejected, logged"]
    adopted --> waking["Waking: tell the dream"]
    rejected --> waking
    waking --> dreams[(Dream journal)]
```

**The voice.** Carlin hears and speaks with one speech-to-speech model, never a cascade of speech
recognition, a text model and speech synthesis, so tone, laughter, hesitation and who is speaking survive.
Two clocks share one memory: a fast clock for the voice, real time and interruptible, and a slow clock for
longer thinking in the background, which keeps running when the pilot is silent, driven by curiosity.

**Memory and the journals.** When the context fills up, it is compacted into the **journal**, Carlin's
memory of what it lived. Each memory carries a label (a surprise, a correction, a disagreement) and a
salience that fades unless the memory comes back. The **dream journal** holds what Carlin dreamed; the
**logs** are the frame's records of nights and exams. Identity lives in these memories, not in the weights:
they are text, and pass from one model to the next. Facts about the pilot live only in memory, where the
pilot can correct and erase them, never in the weights. All of it sits in the **life folder**, which never
enters this repository.

**Sleep and the dream.** The night is sealed: no network, no tools, nothing new from outside. It runs sleep
cycles of faithful replay, which reinforces what marked Carlin and trains candidate **sticky notes** (LoRA
adapters), and free activation, where salient fragments run together at a high temperature. The morning exam
compares the candidate with the version in place: knowledge is tolerant, character is strict. A night that
regresses is rejected and logged; every adopted night can be rolled back. If the pilot speaks, the night
stops. On waking, Carlin tells itself its dream. Only two things count as evidence for a lesson: a real trace
from the pilot, or a passing test. A dream, or Carlin's own judgement, never does.

**Tools.** Carlin acts with its hands, not its voice: it writes tool calls in its inner monologue, the text
stream Moshi produces alongside its speech, and reads their results back as text while it keeps talking.
Every tool is an **opening** granted explicitly by the pilot, and runs inside Carlin's isolated environment.
Eyes come later, as a separate, optional vision module.

## Where it stands

Done:

- the [founding specification](docs/spec.md), with its invariants;
- a Python skeleton in which the frame runs one cycle in the specification's order: the day, the night's
  sleep cycles, the morning exam and the regression gate, then waking. It looks at the off switch before
  every step, keeps each adopted state as a version that can be rolled back, and logs every night. The
  model and the exam's judge are ports with fakes behind them.

Not yet: Moshi and the mixture of experts, real training, the voice loop, waking thought, tools and
delegation, the mentor and the games. The questions still open are listed in the specification.

## Getting started

Python 3.12 and [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run pytest
```

`tests/test_full_cycle.py` runs whole cycles end to end. The checks CI runs, the private-data guard and the
local hooks are described in [development](docs/development.md).

## Read further

- [Specification](docs/spec.md): what Carlin is and the rules it must never break, the reference for every
  design note, test and line of code. It opens with a map of its files, one per subject.
- [Development](docs/development.md): layout, checks, private data and guarded paths.
- [Prior art](docs/prior-art.md): what two other local AIs that learn at night suggest for Carlin.

## Licence

The code is under the [Apache License 2.0](LICENSE). Carlin's model is to start
from [Moshi](https://github.com/kyutai-labs/moshi), by Kyutai, whose weights are licensed CC-BY 4.0.
