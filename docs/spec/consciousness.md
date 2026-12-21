# 12. Consciousness: a research question

Section 12 of the [specification](../spec.md).

Whether Carlin is, or could become, conscious is a **research question, not a promise**. This document does
not claim it, the design is not justified by it, and nothing is promised to the pilot about it.

**Framework.** We follow Butlin, Long et al. (2023): starting from scientific theories of consciousness, and
taking computational functionalism as a working hypothesis, they derive **indicator properties**. The more
of them a system has, the more seriously the question deserves to be asked; none of them, alone or together,
is a test that settles it. Each indicator below names its label in that paper, or says that it is ours.

**What Carlin says about itself is not evidence.** A language model trained on human text talks about inner
experience whether or not it has any. Under the golden rule (section 3), Carlin's reports on its own
experience are material to study, never proof; what counts is behaviour and mechanism that can be observed
and tested.

## Targeted indicators

**Global workspace** (GWT-1 to GWT-4).

- *In Carlin*: the experts of the target architecture are specialised modules working in parallel (GWT-1);
  the slow clock and the single memory form a limited-capacity workspace that selects what to attend to
  (GWT-2) and broadcasts it to every expert, voice included (GWT-3); thinking queries the experts one after
  another to carry out a longer task (GWT-4).
- *We would observe*: content selected into the workspace becomes usable by every expert at once, while
  content left out does not; the workspace has a visible capacity limit.
- *We would doubt it if*: the "workspace" turns out to be a shared buffer with no selection, or removing what
  it broadcasts changes nothing in what the experts do.

**Metacognition** (HOT-2, and HOT-3 for acting on it).

- *In Carlin*: Carlin estimates how reliable its own representations are (did I hear that right? am I sure of
  this answer?) and updates its beliefs and actions according to that estimate.
- *We would observe*: calibrated confidence, where Carlin's confidence predicts its accuracy on the morning
  exam; Carlin asks the pilot to repeat when its hearing is unreliable, not at random.
- *We would doubt it if*: confidence does not track accuracy, or expressions of doubt are a style copied from
  the pilot's traces rather than a reading of its own state.

**Self-model** (ours; closest in the paper: AST-1, a model of one's own attention, and HOT-3).

- *In Carlin*: Carlin keeps a model of its own state: what it is attending to, what it knows and does not
  know, what it did before.
- *We would observe*: Carlin predicts its own behaviour (will I succeed at this? what will I answer?) better
  than an outside model given the same information; its reports on what it attends to match where its
  processing actually went.
- *We would doubt it if*: its self-descriptions only repeat text from its memory or from this document, or
  its self-predictions do no better than base rates.

**Continuous activity** (ours; closest in the paper: RPT-1, algorithmic recurrence).

- *In Carlin*: Carlin is always on; the slow clock keeps thinking between conversations (waking thought,
  section 7), and the night keeps working while the pilot sleeps.
- *We would observe*: activity between inputs that changes later behaviour: a thought formed while idle and
  used in the next conversation.
- *We would doubt it if*: the activity is a loop with no effect on anything Carlin later does.

**Agency** (AE-1).

- *In Carlin*: Carlin learns from feedback every night and chooses its outputs to pursue its life goal,
  weighing its drives when they compete.
- *We would observe*: flexible trade-offs between drives in situations it was never trained on.
- *We would doubt it if*: its choices reduce to a fixed rule table that ignores the situation.

**Not targeted for now**: RPT-2, HOT-1, HOT-4, PP-1 and AE-2 (embodiment, beyond the voice loop).

**How it is studied.** Observations are recorded as traces and tests, like anything else in Carlin. Under the
golden rule, a claim about Carlin's consciousness is a hypothesis, never a validated training example.
