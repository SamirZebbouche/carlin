# The mentor in practice

Sections 4 and 8 of the [specification](../../spec.md).

**How the frame holds the mentor.** At first, the mentor reads all of a day's exchanges once, when the day
ends. Each exchange carries an identifier, and a lesson holds the identifier of the exchange it explains: the
frame keeps a lesson only if it points to an exchange the mentor actually read, and files it in the journal
under the label of a lesson. When the day's exchanges contradict an earlier lesson, the mentor names that
lesson and the exchange that contradicts it, and the frame drops the lesson from the journal; earlier
versions of the journal still hold it (F7). A lesson the mentor marks as a fact about the pilot is replayed at
night like any memory, but the night never trains on it (F18). Only the frame hands the mentor anything: the
model and the day cannot reach it.

**How the mentor scores.** At first, each question of the exam carries its line of the rubric. The mentor
scores each answer against it, between 0 and 1, and an exam's score is the mean over its questions: these are
the knowledge and character scores the regression gate compares, the **mentor's exam**. The mentor reads the
report only once the gate has found no regression. When the mentor's destination has no agreement, nobody
can judge the exam: the night is rejected, and the logs give that reason.
