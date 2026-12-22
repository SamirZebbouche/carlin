# 13. Life folder

Sections 10 and 13 of the [specification](../spec.md).

> **What the life folder holds, and where it never goes**: invariant [F12](../spec.md#life-folder).

The repository holds the code that runs Carlin, never a Carlin. The `.gitignore` excludes the `life/` folder
and, as a safety net, weight and database files anywhere in a working copy. CI refuses any life folder file
and generic personal data, and a local hook refuses a push holding a word of the pilot's denylist (see
[development](../development.md)).

**The pilot's recorded calls.** Recordings of the pilot's voice calls, on two separate tracks, the pilot's
voice on one and the assistant's on the other, serve the nights and the morning exam (section 8). They are the
pilot's private life and stay in the life folder (F12).
