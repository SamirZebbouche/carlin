# Out of scope and open questions

Sections 14 and 15 of the [specification](../../spec.md).

## 14. Out of scope

- **Learning from Claude Code session transcripts** (JSONL): a later source of real traces, specified
  separately when it is taken up.

## 15. Open questions

To be settled by the specification or decision record of the piece of work that needs them:

- the content and size of the first morning exam, and the noise margin once it has been measured;
- how the character exam tells a real slide from the judge's own noise;
- how training on real traces keeps facts about the pilot out of the weights (F18), and how the morning
  exam checks it;
- how pilot reactions (corrections, rephrasings, actual use) are detected from traces;
- where the life folder lives by default, and how it is backed up;
- whether 8 GB of VRAM is enough for a night: it looks very tight, and the number of trials digested per
  night will tell how often nights are short;
- whether the RAM must grow: a 16 GB module is added only if memory actually runs short, weight
  consolidation in 16 bits being the likeliest point;
- how often weight consolidation runs;
- telling several speakers apart when more than one person talks: an open problem. An idea for much later,
  not now: telling the pilot's voice from the others through a diarisation with pyannote, beside the
  speech-to-speech model and not in place of it;
- how many sleep cycles a night holds, and how fast a memory's salience fades;
- how waking thought detects that it is going round in circles;
- whether the dream of a rejected night is still told and kept in the dream journal;
- which generic corpus of conversations, French first with English as a complement, the grouping is
  computed on, and under which licences;
- how Carlin gets to French first from Moshi, whose published weights are declared for English and whose
  pre-training audio is mostly English speech: how much French it understands and speaks at first, and what
  French data the nights need;
- how the grouping is computed (neurons that fire together, as MoEfication clusters them, or another way),
  when it is done, and whether the published blank mixture of experts keeps the default split or takes it;
- whether the processing of the voice does end up in one expert that is always on, as the pilot expects;
- whether, and after how much retraining, the router can switch experts off without breaking the model;
- whether a 4-bit Moshi held entirely on the card, possibly with Kyutai's Rust engine, talks in real time
  on the RTX 2080, and how much precision it loses;
- which tools the pilot opens first, and how Carlin learns to write a tool call in its inner monologue;
- which openly licensed image encoder replaces PaliGemma 2's, and how the vision module plugs into Carlin
  without entering the mixture of experts;
- which mentor Carlin starts with, and whether it should read the exchanges more often than once a day, or a
  sample of them rather than all;
- how fast the salience of a lesson fades;
- how the local judges are trained on the lessons, when, and how a drift of theirs is caught before it
  steers a night;
- which French text-to-speech model reads the corrected answers, under which licence, which of its voices
  becomes Carlin's, and whether it gives each word's timing itself;
- how Moshi is retrained on Carlin's voice before the first night: on which data, on which hardware, before or
  after the slicing, which check says that the two voices match, and whether a change of model runs it again;
- how the morning exam catches a voice that copies the flat tone of the readings;
- which test stands behind each trial a local judge rewards, for trials whose outcome no existing test
  checks;
- which tasks Carlin delegates, to which sessions, and what it may send them;
- which games follow the game of sequences, and whether a quarter of their levels is enough for the game
  exam, once its noise is measured;
- how the sandbox's isolated WSL2 runs the game exam so that only the score comes out, beyond what the
  frame's code enforces on the fake model;
- which licence the blank mixture of experts is published under (CC-BY 4.0, like Moshi, being the simplest),
  and whether it is published in 16 bits, before the 8-bit quantisation, or in both.
