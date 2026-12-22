# 10. Architecture

Sections 10 and 11 of the [specification](../spec.md).

The target shape, which the first step does not have to reach:

- **One model**, a mixture of experts (MoE), with **voice experts** (hearing and speaking) and **thinking
  experts** (reasoning). One model keeps one "I": no separate voice persona.
- **Two clocks**: a **fast clock** for the voice, so that Carlin listens and answers in real time and can be
  interrupted; a **slow clock** for thinking, which runs longer reasoning in the background and feeds the
  voice when it is ready.
- **One memory**, shared by both clocks and every expert.
- **The night retrains the hearing too**: the part that listens learns the pilot's voice, accent and
  vocabulary from real traces, under the same evidence rule and the same gate.

The mixture of experts itself, its hardware and its engine: [the mixture of
experts](details/mixture-of-experts.md).

## Speech to speech

**Speech to speech from the start.** Carlin hears and speaks with one speech-to-speech model, never with a
cascade of speech recognition, a text model and speech synthesis. A cascade throws away what does not
survive transcription, and Carlin needs it:

- **tone and paralinguistics**: how something is said, not only what is said;
- **non-verbal sounds**: laughter, sighs, hesitation, the sounds of the room;
- **who is speaking**: telling the pilot's voice from another one.

The price is accepted: a speech-to-speech model starts less capable at reasoning than a text model of the
same size. The nights are there to make it grow, and delegation covers what it cannot do yet (section 10).

## Three horizons of learning

- **Short term, the context**: what Carlin holds in its working memory.
- **Medium term, the adapters**: the sticky notes the recent nights produced.
- **Long term, the merged weights**: what weight consolidation made permanent.

**These horizons describe what the model has learned, not who Carlin is.** Identity still lives in the memory
(F9): weights, merged or not, can be rebuilt from the memory on a new model, never the other way round.

Weight consolidation is a change like a night: it is adopted only if it passes the morning exam (F6), and the
previous base and adapters are kept until it is (F7).

How the adapters are folded into the weights: [weight
consolidation](details/mixture-of-experts.md#weight-consolidation).

## Hands: acting through tool calls

Carlin acts on its environment with its hands, not with its voice.

- **Tool calls in the inner monologue**: Carlin calls a tool by writing the call in its inner monologue, the
  text stream Moshi produces alongside its speech; it never speaks a command aloud. What the tool returns
  comes back as text injected into its context: a tool's result, read by the one "I" (section 7).
- **Talking while acting**: Carlin keeps talking while an action runs. A long action goes to the background,
  and Carlin talks about it when its result arrives: beyond about three seconds, waiting for a result
  degrades a full-duplex conversation (MoshiRAG).
- **Every tool is an opening**: each tool is granted explicitly by the pilot (section 9), and runs inside
  Carlin's isolated WSL2 (section 11). The night has no tools (F17).
- **Not a cascade**: Carlin still hears and speaks with one speech-to-speech model (section 11); text is only
  how its hands work and how their results come back.

## Delegating the substance

Carlin's strength is not raw intelligence but knowing when and to whom to hand a task.

- **Delegate, then synthesise and explain**: when work is beyond it, Carlin hands its substance to a more
  capable session, through a tool call. When the result comes back, Carlin synthesises it and explains it to
  the pilot in its own words, as the one "I": the session is a tool, never another self (F1).
- **A result is material**: what a session returns is another model's work; it becomes evidence only
  through a passing test or a trace from the pilot (section 3).
- **Every session is an opening**: each place Carlin may delegate to is granted by the pilot; one outside
  the pilot's machine needs the pilot's agreement for that destination, revocable at any time (section 1).
  The night delegates nothing (F17).

The eyes come later: [an optional vision module](details/vision.md).
