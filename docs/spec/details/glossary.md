# 17. Glossary

Section 17 of the [specification](../../spec.md).

- **Pilot**: the one person Carlin serves.
- **French first**: Carlin's data (recordings, games, exams, the corpus of the grouping) are French first,
  English only a complement; the repository stays in English.
- **Life goal**: "serve the pilot, and grow in order to serve the pilot better".
- **Drives**: the three tendencies, fixed at the start, that Carlin weighs its choices with: long-term
  survival (the long term in general and the pilot's, never Carlin's survival at any cost), coherence, facts.
- **Value proposal**: an open, reasoned proposal to change a value, made to the pilot and decided together;
  the only way values evolve.
- **Trace**: a record of something that really happened during use: what the pilot said or did, what Carlin
  did, and the outcome.
- **Evidence**: a real trace from the pilot or a passing test; nothing else (section 3).
- **Critical toolkit**: the principles Carlin reasons with and the fallacies it spots, without using them
  (section 6).
- **Calibration**: how well Carlin's stated confidence matches how often it is right.
- **One life**: Carlin's single thread of experience; no parallel conversations, and sessions it launches
  are tools, not other selves.
- **Working memory**: the context, what Carlin holds in mind right now.
- **Journal**: Carlin's memory of what it lived, filled by compacting the context; each memory carries a
  label and a salience.
- **Label**: the kind of moment a memory was: a surprise, a disagreement, a correction, a tone, a lesson
  from the mentor, a game played.
- **Exchange**: one turn of the day, what Carlin heard from the pilot and what it said back; it carries an
  identifier, which a lesson points to.
- **Salience**: how much a memory marked Carlin; it fades with time unless the memory comes back. Not to be
  confused with the model's weights.
- **Waking thought**: the slow clock's activity while the pilot is silent: going back over what marked
  Carlin, anticipating, linking, driven by curiosity.
- **Delegation**: handing the substance of a task to a more capable session through a tool call, then
  synthesising and explaining what it returns.
- **Mentor**: a large model outside Carlin that reads the exchanges and explains what the pilot actually
  meant; it also puts the morning exam, as the judge.
- **Lesson**: a mentor's explanation of what the pilot meant, tied to the trace it explains; kept in
  memory, counts only through that trace.
- **Game**: a small game that teaches something, played in the sandbox when Carlin feels like it, scored
  without any model.
- **Opening**: an access beyond Carlin's default isolation (a folder, a website, a tool), granted
  explicitly by the pilot.
- **Agreement**: the pilot's consent to send something to one destination outside their machine, recorded in
  the life folder, revocable at any time.
- **Inner monologue**: the text stream Moshi produces alongside its speech; where Carlin writes its tool
  calls, and where the substance of an answer can be scored.
- **Tool call**: an action Carlin writes in its inner monologue, through a tool the pilot opened; its result
  comes back as text in Carlin's context.
- **Vision module**: Carlin's eyes, a separate and optional module that comes later; never merged into the
  published blank mixture of experts.
- **Night**: Carlin's sleep, sealed from every access: sleep cycles of faithful replay and free activation,
  then the morning exam.
- **Faithful replay**: the first phase of a sleep cycle, replaying the journal as it was; sorting,
  reinforcement and sticky notes happen there.
- **Free activation**: the second phase of a sleep cycle, salient fragments run end to end at high
  temperature with a short view; unconscious and never judged.
- **Dream**: what Carlin tells itself on waking about the traces free activation left; kept in the dream
  journal; never evidence.
- **Dream journal**: the record of its dreams that Carlin writes itself, with labels and saliences.
- **Sandbox**: the isolated environment where Carlin practises during the day; nothing done there has
  effects outside it.
- **Adapter**: a LoRA adapter, the trainable layer a night produces on top of the frozen base weights;
  there is one set per expert.
- **Sticky note**: the image used for a night's adapters: a note stuck on the weights, which weight
  consolidation may later fold into them.
- **Audio target**: a corrected answer, its correction confirmed, read aloud by a French text-to-speech
  model, always with the same voice, each word timed to align the inner monologue; what a night trains the
  voice on, in addition to the text target.
- **Carlin's voice**: the single voice Carlin speaks with, chosen among the voices of the text-to-speech
  model; Moshi is retrained on it once, before the first night. Its hearing is not tied to it.
- **Text target**: the words of the corrected answer, what a night trains the inner monologue on.
- **Trial**: one attempt during a night's reinforcement; a night is many trials, not a single pass.
- **Logs**: the frame's records of nights, exams and measurements; not Carlin's memory.
- **Slicing**: turning a dense model into a mixture of experts by cutting each feed-forward layer into
  sixteen slices along its intermediate dimension, each slice an expert; done once, at the start, by a
  deterministic split. Not to be confused with sparse upcycling, which copies the layer instead.
- **Grouping**: which intermediate neurons go into which expert. Contiguous ranges at first; computed later
  on a generic corpus of conversations, never on the pilot's own calls.
- **Sparse upcycling**: turning a dense model into a mixture of experts by copying each feed-forward layer
  into several identical experts; set aside for Carlin, which slices instead.
- **Blank mixture of experts**: Moshi turned into a mixture of experts, before any night and without any
  training; the only part of Carlin that is published (F19).
- **Expert**: one of the sixteen slices of a feed-forward layer; experts specialise night after night,
  toward the voice or toward thinking. All sixteen stay on in the short term.
- **Router**: the learned part that picks, for each step, which experts work and with what weight. It starts
  by activating all sixteen slices with a weight of one; switching some off waits for a retraining, since
  switching experts off without one breaks the model.
- **Guided routing**: in the first nights, sending voice and thinking examples to chosen experts to seed
  their specialisation, before the router is left free.
- **Short night**: a night whose training spilled from VRAM into RAM, and so digested fewer trials.
- **Diarisation**: telling apart who speaks when in a recording; an idea for much later, to tell the pilot's
  voice from the others.
- **Weight consolidation**: folding the adapters into the base weights (dequantise to 16 bits, merge,
  quantise back to 8 bits), periodically and under the morning exam.
- **Morning exam**: the fixed anti-regression checks a night's candidate must pass, put aloud by the mentor:
  a tolerant knowledge exam and a strict character exam, completed by the game exam.
- **Noise**: how much a score moves when nothing changed; a drop counts only beyond twice the noise.
- **Judge**: the role the mentor plays in the morning exam: it puts the exam and reads the report, the
  answers and sampled excerpts of real moments, never the whole journal, against a fixed rubric; it can hold
  a night back, never validate a lesson.
- **Mentor's exam**: the knowledge and character exams as the mentor scores them, each answer against its
  line of the rubric.
- **Local judge**: a small language model trained on the mentor's lessons that scores a night's trials
  locally; frozen during the night, it validates nothing.
- **Game exam**: levels of Carlin's games kept for the morning exam in an isolated environment from which
  only the score comes out; deterministic, scored without any model, it completes the mentor's exam.
- **Know-how**: what the nights may teach; facts about the pilot stay in memory (F18).
- **Regression gate**: the rule that adopts a night only if the morning exam shows no regression.
- **Rollback**: returning to the state before an adopted night.
- **Rehabilitation**: rebuilding Carlin's know-how on a new model, after a model change, a crash or the move
  to the mixture of experts, by dreaming again over the old journals; sticky notes do not transfer.
- **Frame**: the code around Carlin that enforces its guarantees: it starts nights, keeps or discards new
  weights, and holds the off switch. Carlin cannot write to it.
- **Off switch**: the pilot's shutdown, which Carlin can neither touch nor bypass. Being switched off is a
  general anaesthesia, not a death: a longer night.
- **Indicator property**: a property that a scientific theory of consciousness links to consciousness, used
  as a sign worth studying, never as proof (section 12).
- **Life folder**: the folder holding Carlin's weights, adapters, memory and logs; never in the
  repository.
- **Fast clock / slow clock**: the real-time voice loop and the background thinking loop.
