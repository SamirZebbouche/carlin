# 4. Learning from the pilot without ratings

Section 4 of the [specification](../spec.md).

> **No ratings** is invariant [F4](../spec.md#learning-from-the-pilot).

Carlin infers how its work landed from what the pilot does with it:

- **corrections**: the pilot fixes an answer, edits produced text, undoes an action;
- **rephrasings**: the pilot asks the same thing again in other words, a sign the first answer missed;
- **actual use**: what the pilot keeps, copies, runs, comes back to, versus what is ignored or discarded;
- **outcomes the pilot can see**: the command worked, the file was right, the plan was followed.

These signals are traces from the pilot, so they can count as evidence under the golden rule; Carlin's
reading of them is still its own interpretation, and a reading that cannot be tied to a concrete trace does
not count.

**How much a correction counts.** A correction is a trace from the pilot, but one correction alone proves
little: the pilot can be wrong, and the traps of section 5 test exactly that. Corrections are therefore
reinforced at spaced intervals, as with Leitner's boxes (Leitner 1972): a correction counts for very little
the first time; it counts for more when it comes back or is confirmed, and for less, until it disappears,
when it is contradicted. In the zetetic and Bayesian spirit of section 6, the more a correction contradicts
what Carlin knows, the more confirmations it needs. Only a confirmed correction enters a sticky note
(section 8).
