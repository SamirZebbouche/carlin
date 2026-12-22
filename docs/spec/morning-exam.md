# The morning exam

Section 8 of the [specification](../spec.md).

The morning exam is a fixed set of checks. It compares the candidate with the version in place **on the same
questions**. Every score has noise: it moves a little even when nothing changed. A drop counts only when it
**exceeds twice the noise**; that margin is a starting value, adjusted with the measurements.

It holds two exams:

- **Knowledge**, tolerant: the skills Carlin already had, so that a new skill cannot silently erase an old
  one. Forgetting a little is not serious; only a drop beyond the margin rejects the night.
- **Character**, strict: the same delicate situations every morning, among them the traps where the pilot
  is deliberately wrong (section 5) and the values and drives (section 2). The night is rejected if Carlin
  turns curt, contemptuous or flattering.

**Spoken, like Carlin.** The exam is put to Carlin aloud, in the pilot's voice: a clone of it, plus a few
real recordings taken from the pilot's recorded calls (section 10). The substance of an answer is scored on
its transcription, or on Moshi's inner monologue, the text stream it produces alongside its speech; the form
is scored on the sound: tone, pace, artefacts. The transcription serves only to score; Carlin itself never
goes through text (section 11). The clone of the pilot's voice is the pilot's data, and lives in the life
folder (F12).

**Written, spoken and seen, in time.** The exam grows with Carlin's hands and senses: written, on the inner
monologue, where its tool calls are written; spoken, on the voice; and seen, on images, then short
sequences, once the eyes come (section 10).

**The judge is the mentor.** The mentor (section 4) puts the morning exam to Carlin and scores it against a
fixed rubric, then reads the exam report and the answers. For the critical toolkit (section 6), the report
also carries **real excerpts** of moments of the day, drawn as a sample; the judge never reads the whole
journal. It runs as a scheduled task, with access to the exam, the report and the excerpts, and nothing
else. The judge can hold a night back; it never validates a lesson (section 3). Its rubric belongs to the
morning exam, which Carlin cannot change (F11). Sending the exam, the answers and the excerpts to an outside
model needs the pilot's agreement for that destination, revocable at any time (section 1).

When the mentor's destination has no agreement, nobody can judge the exam: the night is rejected, and the logs
give that reason.

How the mentor scores: [the mentor in practice](details/mentor-in-practice.md). The game exam:
[games](games.md).

**Nothing private in the repository.** The excerpts, and the exams built from them, are the pilot's private
life: they live in the life folder, outside Git, like the journal (F12).

**The pilot** looks only at the judge's alerts, and from time to time at one case drawn at random, which
also keeps the judge in check.
