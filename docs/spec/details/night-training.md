# The night's training in practice

Sections 8 and 10 of the [specification](../../spec.md).

**Many trials.** A night's reinforcement is many trials, not a single pass. How many trials the RTX 2080
digests in a night is the first real test of this design; it is measured every night and kept in the logs.
If it is not enough, the options are: reinforce mostly on text, rent a GPU one night a week, or add a second
card. Renting a GPU would send Carlin's life outside the pilot's machine, so it waits for the pilot's
explicit decision (section 1).

**Short night**: when a night's training does not fit in VRAM, it spills into RAM. The night still runs, more
slowly, and digests fewer trials. The **number of trials digested** is measured every night and kept in the
logs, so short nights show.

**Choosing Carlin's voice.** The pilot prefers a female voice. Its licence must allow commercial use: CC0 or
CC BY. In Kyutai's collection of text-to-speech voices (see References), that leaves out the voices taken from
Expresso and EARS, both non-commercial. Moshi's own two voices, Moshiko and Moshika, are not in that
collection, so neither can be Carlin's voice as it is: hence the retraining before the first night (section 8).

**The voice chosen.** The pilot chose speaker 12080 of the French part of CML-TTS, in Kyutai's collection:
`cml-tts/fr/12080_11650_000047-0001_enhanced.wav`. It is under CC BY 4.0, so CML-TTS is credited wherever
Carlin's voice is described or shared (see References).
