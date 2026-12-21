# 11. First step

Section 11 of the [specification](../../spec.md).

The first working Carlin targets the hardware at hand: an **NVIDIA RTX 2080 with 8 GB of VRAM** and
**32 GB of RAM**.

Why speech to speech from the start: [architecture](../architecture.md#speech-to-speech).

- **Starting point**: **Moshi turned into a mixture of experts**, not Moshi alone (section 10). At first
  this mixture of experts behaves like Moshi, up to rounding: its sixteen slices, all active, add up to each
  original layer, and all sixteen stay active in the short term.
- **Base model**: **Moshi**, Kyutai's full-duplex speech-to-speech model, from which the mixture of experts
  is made. Its weights are published under CC-BY 4.0, so Kyutai is credited wherever Carlin's weights are
  described or shared (see References).
- **Languages**: Python and PyTorch for the core, day and night (section 10). Rust, through Kyutai's Rust
  engine, is a candidate for talking in the meantime, to verify, and an option for the voice loop if its
  latency requires it.
- **System**: WSL2 on the pilot's Windows machine, with access to the GPU. Carlin is **isolated by
  default**: no automatic access to the Windows drives, no launching of Windows programs, a filtered
  network. Every opening is explicit and granted by the pilot, as trust grows (section 9).

The first step keeps the invariants of this document; only the architecture is simplified.
