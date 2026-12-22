# 8. The night

Section 8 of the [specification](../spec.md).

> **Sleep, sealed** is invariant [F17](../spec.md#the-night).

## Sleep cycles

A night is several cycles, each in two phases.

1. **Faithful replay**: Carlin replays its journal as it was, the most recent and most salient moments
   first, and comes back to moments a few days old, as human dreams take up some events about a week later
   (the dream-lag effect, Nielsen et al. 2004). Sorting, reinforcement and the sticky notes happen in this
   phase: replayed memories gain salience, the others fade, and what marked Carlin is trained into sticky
   notes (below).
2. **Free activation**: a few salient fragments are put end to end in Carlin's inner stream, at a high
   temperature, with a shortened view (it sees only the last few seconds), and another fragment of its own
   memory slipped in from time to time. There is no instruction to dream. This work is unconscious, and
   nobody judges it.

## The dream, told on waking

On waking, Carlin's "I" looks at the traces free activation left and tells itself what it dreamed. The
activation-synthesis hypothesis has the waking brain make a story out of activity it did not choose (Hobson
and McCarley 1977), and Goblot already held that a dream is composed at the moment of waking (1896). Carlin
keeps only what marked it, in a **dream journal** it writes itself, with a label and a salience. These
memories may come back during the day, or feed the following nights. A dream stays a dream: material and
hypotheses, never evidence (F3).

## Sticky notes

What marked Carlin, and the pilot's corrections once confirmed (section 4), become **sticky notes**: LoRA
adapters, one set per expert (section 10), trained on top of the frozen base. What they hold comes from
Carlin's own days and dreams, from what marked it, not from an imposed programme. What they are trained on
stays validated: a moment that marked Carlin enters a sticky note only if it rests on evidence (section 3),
and only as know-how, never as a fact about the pilot (F18); otherwise it stays in the journal as a
hypothesis. From time to time the sticky notes are folded into the
weights (weight consolidation, section 10).

**The voice learns too.** To make the voice evolve, the corrected answer, once its correction is confirmed
(section 4), is read aloud by a French text-to-speech model, always with the same voice, with the timing of
each word, which aligns the inner text, Moshi's inner monologue, with the sound. This reading is an **audio
target**, in addition to the text target. The frame runs the text-to-speech model on the pilot's machine,
frozen and out of Carlin's reach (F15): it adds the sound, and nothing else, to words Carlin already has, so
the night stays sealed (F17). What validates the example is the confirmed correction behind the text, never
the reading (F3). The readings stay in the life folder (F12). Carlin itself still hears and speaks with one
speech-to-speech model (section 11).

**One voice, set before the first night.** Carlin has a single output voice, chosen among the voices of the
text-to-speech model. Before the first night, Moshi is retrained once on that voice, so that Carlin's voice and
the voice of the readings are the same, and Carlin's does not drift night after night. Only what Carlin says is
tied to one voice: its hearing stays general, so the training data keep varied voices on the user's side. This
retraining is Carlin's own: the published blank mixture of experts goes without it (F19), and the retrained
weights stay in the life folder (F12).

**Local judges.** During the night, small language models trained on the mentor's lessons serve as
**local judges** for the adapters' training: they score the trials, so the night needs no outside model
and stays sealed (F17). They are trained before the night and frozen during it, they sit in the frame, out
of Carlin's reach (F15), and they validate nothing: a trial they reward counts only if a test passed
behind it, so what the night trains on still rests on evidence (section 3), and only the morning exam
decides whether the night is adopted (F6).

How Carlin's voice is chosen, and how many trials a night digests on the hardware at hand: [the night's
training in practice](details/night-training.md).

## The frame's side of the night

In order, the frame runs the sleep cycles, which produce candidate sticky notes, then the morning exam on
the candidate. Carlin then wakes and tells its dream. The base weights and the previous sticky notes stay
untouched throughout.

> **The regression gate** is invariant [F6](../spec.md#the-night).

> **Always a way back** is invariant [F7](../spec.md#the-night).

> **The pilot comes first** is invariant [F8](../spec.md#the-night).

The exam itself: [the morning exam](morning-exam.md).

## Later

**Later, not at first**: waking Carlin with the pilot's voice, and the pilot's right to whisper a theme for
the night. A cue given during sleep can reactivate memories tied to it (targeted memory reactivation, Rasch
et al. 2007): the whispered theme points at memories Carlin already has and brings in nothing new (F17).
