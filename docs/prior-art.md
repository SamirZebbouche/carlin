# Prior art

Two open-source projects already run a local AI that learns at night: **Gustav** and **opentruffle**. This
document records what we learned by reading their code, and what Carlin could take from them or set aside.

**These are suggestions, not decisions.** Decisions live in [the specification](spec.md), and the pilot
settles them. A suggestion below becomes part of Carlin only once the specification says so.

**Ideas only, never code or text.** Gustav declares an MIT licence in its `pyproject.toml` but ships no
licence file and names no copyright holder, so we treat it as unlicensed. opentruffle is AGPL-3.0. Nothing
from either project is copied into Carlin; this document describes them in our own words. Their clones live
outside this repository and never enter it.

| Project | Studied at | Size | Stack |
|---|---|---|---|
| Gustav, <https://github.com/gut-engel/gustav> | commit `268ecdd`, 2026-11-19 | ~230 files | Python, systemd, SQLite, PyTorch |
| opentruffle, <https://github.com/cgaspart/opentruffle> | commit `1fb4fda`, 2026-12-16 | ~1,350 files | TypeScript core, Python trainer, Podman, SQLite |

File paths below are relative to each project's root at the commit studied.

## Gustav

A single Python daemon that chats by day and, when the machine is idle, runs a sleep pipeline that trains
LoRA adapters on a 4-bit base model and promotes them only through a regression gate.

### How it works

- **Always on**: one daemon owns chat, scheduling, sleep and supervision; a systemd unit only restarts it on
  failure, with no timer (`src/gustav/daemon.py`, `packaging/gustav.service`). The GPU is an exclusive lease:
  chat holds it while serving, and the sleep pipeline asks for it, which unloads the chat model
  (`src/gustav/core/gpu_lease.py`).
- **When it sleeps**: the decision is a pure function of a time window, idle time, the amount of pending
  material and a manual request, with vetoes for GPU temperature, other GPU users, cooldown and paused
  learning. An interrupted run outranks starting a new one (`src/gustav/core/scheduler.py`).
- **The night's steps**: snapshot, consolidation, reflection, documentation fetch, study, practice, dreaming,
  training, gate, then housekeeping and a report (`src/gustav/sleep/pipeline.py`). Each step runs in a child
  process, is journaled in SQLite, and declares what to do after a crash: restart, resume, roll back or skip.
- **Interruption and crashes**: when the user comes back, a stop flag is checked between steps and at every
  training step, and the GPU is handed back. On start-up, a recovery pass marks unfinished runs as
  interrupted, applies each step's crash policy and removes half-written staging folders
  (`src/gustav/core/recovery.py`).
- **Training data**: explicit commands (`/correct`, `/good`, `/bad`), facts extracted and checked against the
  source message, practice tasks solved under a compiler or tests, and dreams kept only when they pass a
  verifier. Corrections weigh ten times a thumbs-up and are always trained on. Implicit signals (rephrasing,
  "that's wrong") are only counted for human review, never trained on (`src/gustav/learn/examples.py`,
  `src/gustav/sleep/stages/consolidation.py`, `src/gustav/wake/implicit.py`).
- **The gate**: the candidate and the active adapter answer the same prompts at temperature 0 in one process.
  A held-out suite, split by a hash of each example so it never leaks into training, must improve strictly;
  a retention suite of earlier lessons may lose at most a small tolerance. Too few held-out items means the
  night is skipped, a disabled gate means nothing is promoted, and at most one module is promoted per night
  (`src/gustav/sleep/stages/gate.py`).
- **Rollback**: adapters are numbered versions behind an `active` link swapped atomically, with a one-call
  rollback (`src/gustav/inference/adapters.py`). Before any weight change, a guard takes a snapshot with
  SHA-256 manifests and refuses to proceed if it cannot verify it (`src/gustav/backup/`).
- **Memory**: one SQLite file with append-only migrations; facts are never edited, a newer fact supersedes
  an older one. Facts are also trained into a dedicated adapter.
- **Tools**: the model writes Python tools at night; they pass mechanical checks, run in a restricted
  process (which the authors say is not a security boundary), and become callable only after a human
  approves them (`src/gustav/tools/`).
- **Self-change limits**: the daemon may tune a small block of performance settings, never its own code nor
  any threshold that decides what is learned (`src/gustav/optimize/tuner.py`).

### What it does well

1. **A gate that fails closed**: an equal score does not count as progress, too few items means no
   decision, a disabled gate promotes nothing, and one promotion per night keeps any breakage attributable.
2. **A held-out split that cannot leak**: the split is fixed by a hash of each example, not drawn per night.
3. **No weight change without a verified backup**, with automatic restore on error.
4. **An explicit crash model**: a journal, a declared policy per step, recovery before serving again.
5. **Learning signals ranked by reliability**: tests and verifiers count, a thumbs-down only opens a question,
   implicit signals never train on their own.
6. **A clean day/night handover** through the GPU lease, with preemption when the user returns.

### What it does less well

1. **The user is always right**: a correction is "the answer", weighted ten times, never held out, and then
   reused as the retention suite. A wrong correction gets entrenched, and the gate would later punish its
   fix. No test has the user deliberately wrong.
2. **Rating commands**: the strongest signals come from commands the user must type.
3. **Weak scoring outside code**: free-text answers are scored by embedding similarity or word overlap
   against a reference; only code has a real verifier.
4. **A noisy gate**: any improvement above zero on as few as eight items can promote a night; there is no
   significance test.
5. **Facts in the weights**: a fact trained into an adapter is hard to retract, and nothing checks that a
   retracted fact is unlearned.
6. **A thin identity**: values and identity are a short system prompt.

### For Carlin

Worth taking:

- **The fail-closed rules of the gate** (an equal score is not progress, too few items means no decision,
  disabled means never promote, one change per night) for the regression gate, F6 in [the
  night](spec/night.md).
- **The hash-fixed held-out split** for the morning exam, so exam material never leaks into training.
- **The snapshot guard with checksums** before any weight change, for F7 in [the night](spec/night.md) and for
  weight consolidation in [three horizons of
  learning](spec/details/mixture-of-experts.md#weight-consolidation).
- **The journaled night with a crash policy per step**, so that a power cut, which the [off
  switch](spec.md#identity-and-evolution) treats as a longer night, never leaves half-written state.
- **The scheduler as a pure, testable function** with vetoes, for when a night starts; in Carlin the
  [frame](spec.md#identity-and-evolution) owns that decision (F15).
- **The GPU lease** between day and night, adapted to [where the experts
  live](spec/details/mixture-of-experts.md#where-the-experts-live): the voice experts stay pinned, so the
  lease would cover training memory, not the voice.
- **Self-tuning limited to performance settings**, never thresholds: the same line as F11 and F15.

Worth setting aside:

- **Rating commands**: Carlin has none (F4, [learning from the pilot](spec/learning-from-the-pilot.md)).
- **"The correction is the answer"**: Carlin rewards results, and the pilot can be wrong ([against
  flattery](spec/against-flattery.md), F5). A correction is a trace, strong evidence of what the pilot wanted,
  not proof that it was right.
- **Reusing past corrections as the retention suite** without a way to retire a wrong one.
- **Identity as a system prompt**: Carlin's identity lives in its memories (F9).

Worth keeping in mind: Gustav's refusal to train on implicit signals is a warning for Carlin, which relies
on them (F4). Carlin's answer is the golden rule: a reading of the pilot's reaction counts only when tied to
a concrete trace and, where possible, to an outcome the pilot could see.

## opentruffle

A self-hosted personal AI appliance: an always-on core service, local engines in containers, a structured
memory, autonomous tools, and a nightly "Dream" that turns the day's corrections into lessons and trains a
QLoRA adapter, promoted only through a statistical gate.

### How it works

- **Always on**: one Node core service under systemd holds every module; the language model, embeddings,
  search and browser run as rootless Podman containers bound to loopback. A chat turn is queued, run by an
  agent loop with step and time limits, and every tool call passes a permission gate
  (`docs/architecture.md`, `packages/agent/src/run-manager.ts`).
- **When it dreams**: automatically inside a night window once the user has been idle for a while, or on a
  manual request. The night moves through explicit states: generating lessons, training, evaluating, then
  promoted or rejected, or skipped when there is too little material (`packages/dream/src/orchestrator.ts`).
- **Interruption and crashes**: any user message wakes the Dream: training stops, the trainer checkpoints,
  and the chat engines come back. An aborted night may resume later the same night, a bounded number of
  times, only if its preconditions still hold (adapter present, time and disk left). On boot, a recovery pass
  closes open nights, removes orphan trainer containers and restarts the engines from a persisted marker.
- **Training data**: no ratings. "Moments" are detected from what the user does: a draft edited before
  sending, an action rejected at the permission gate, a tool error followed by a recovery, a correction or a
  dispute spotted by a phrase pattern, a change in a behavioural note. Each moment becomes at most one general
  rule ("when X, do Y"), linted against copying the original answer and against facts that only appeared
  later (`packages/dream/src/datagen.ts`, `packages/dream/src/lint.ts`).
- **Self-distillation**: the same model, given the lesson, acts as teacher for itself without it; prompts are
  rebuilt exactly from stored manifests. Training runs in a container with no network, the base model and the
  evaluation pack mounted read-only (`packages/dream/src/trainer-client.ts`).
- **The gate**: 20 metrics in the code (general capability, generation and personalization), compared with
  the current best adapter. A paired bootstrap gives the noise of each difference; the night is rejected if
  any metric regresses beyond twice that noise or a fixed margin, and promoted only if a personalization
  metric improves beyond twice the noise. Missing or malformed metrics reject (`packages/dream/src/gate.ts`).
  Held-out lessons are split by day, so evaluation days are never trained on.
- **Rollback**: every adapter is kept with a status (candidate, active, previous, retired, rejected); going
  back to the previous one is an instant swap, persisted across restarts.
- **Memory**: one SQLite file with full-text search, vectors and an entity graph; records are bi-temporal
  (superseded, never overwritten) and carry a trust level. External content (mail, web pages) may be stored
  as facts, but is never turned into the user's profile or wishes. Retrieval fuses several rankings.
- **Self-change limits**: the gate, the evaluation pack and the trainer are core code shipped as a signed
  release; the model only gets read-only Dream tools.

### What it does well

1. **A statistically grounded gate** that fails closed and compares with the best adapter so far.
2. **Waking on any user message**, with bounded resumes and preconditions, and a recovery pass on boot.
3. **Learning from what the user does, not from ratings**: edited drafts, rejected actions, recovered errors.
4. **Traceable lessons**: exact prompts rebuilt from manifests, lint against copying and against future facts.
5. **An offline trainer** behind a typed contract, with the gate and evaluations out of the model's reach.
6. **Honest limits**: its status document lists what is not yet verified and what it cannot do.

### What it does less well

1. **Unverified at full scale**: a real run of several nights with real conversations has not been done yet,
   so whether its small lessons ever pass the gate is unknown.
2. **Rewarding agreement**: the personalization metrics reward matching the user, and no test has the user
   deliberately wrong, so flattery could grow unseen.
3. **Thin correction detection**: phrase patterns plus notes written by the model; the lint is a filter, not
   a guarantee.
4. **Heavy for one person**: a large TypeScript monolith, containers, privileged helpers, several engines.
5. **Drift between documentation and code** (metric count, which layers are trained).
6. **Forgetting stops at the weights**: deleting a memory does not remove what an adapter learned from it.

### For Carlin

Worth taking:

- **Wake on any word from the pilot, with bounded resumes** and explicit preconditions, for F8 in [the
  night](spec/night.md).
- **Boot recovery with a persisted marker** of what the night stopped, for F7 and the [off
  switch](spec.md#identity-and-evolution).
- **The trainer offline, with the base and the exam mounted read-only**, as one concrete way to make the
  [frame](spec.md#identity-and-evolution) hold (F11, F15).
- **A noise-aware gate**: paired bootstrap, reject on any regression beyond the noise or a fixed margin,
  promote only on a real gain, fail closed. This is a candidate answer to "what counts as a regression in
  numbers" in [open questions](spec/details/open-questions.md#15-open-questions).
- **Moments as implicit signals**: edited drafts, rejected actions and recovered errors fit the signals of
  [learning from the pilot](spec/learning-from-the-pilot.md) well.
- **Exact prompt manifests** behind every lesson, so each lesson points to its trace
  ([the golden rule](spec.md#3-the-golden-rule-what-counts-as-evidence)).
- **Trust levels in memory**: what arrives without the pilot (mail, web pages) is never taken as the
  pilot's own wishes.
- **A memory watchdog** for training, useful when a [short night](spec/details/night-training.md) spills into
  RAM.

Worth setting aside:

- **Personalization metrics alone as the reason to promote**: Carlin's morning exam also needs the traps where
  the pilot is deliberately wrong ([against flattery](spec/against-flattery.md), F5).
- **The general-purpose engine**: it serves a text model through llama.cpp, which Carlin rejected for Moshi
  ([runtime engine](spec/details/mixture-of-experts.md#runtime-engine)).
- **Training only shared layers and freezing the routed experts**: Carlin's specialisation relies on adapters
  per expert ([from Moshi to a mixture of
  experts](spec/details/mixture-of-experts.md#from-moshi-to-a-mixture-of-experts)).
- **The size of the system**: Carlin's first step should stay small enough for one person to read.

## What neither project does

- **No test where the user is wrong**: both reward agreeing with the user in some form. Carlin's morning-exam
  traps ([against flattery](spec/against-flattery.md)) have no precedent here and must be designed from
  scratch.
- **No values beyond a prompt**: neither has fixed values, drives or an open way to change them
  ([values](spec.md#2-values)).
- **No speech in the learning loop**: both learn on text. Nothing tells us how to score a speech-to-speech
  answer in the morning exam.
- **No way to unlearn**: both keep what an adapter learned after the source is deleted; Carlin's weight
  consolidation would make that permanent.

## Questions these readings raise

For the pilot to settle in the specification, if and when the work needs them:

1. Should the morning exam measure noise with a paired bootstrap, and with which margins?
2. Should facts about the pilot stay in the memory only, or also be trained into the weights, given that
   weights cannot forget?
3. How is a spoken answer scored in the morning exam?
4. Is a correction by the pilot strong enough to train on directly, or must it also be backed by an outcome
   the pilot could see?
5. On which operating system does Carlin run first, given that both projects assume Linux for their
   sandboxing and services?

The pilot has settled all five; the answers are in the specification: [the morning exam](spec/morning-exam.md)
for the first and third, [facts about the pilot](spec.md#facts-about-the-pilot) for the second, [how much a
correction counts](spec/learning-from-the-pilot.md) for the fourth, and [first
step](spec/details/first-step.md) for the fifth.
