# The mixture of experts

Section 10 of the [specification](../../spec.md).

## From Moshi to a mixture of experts

**Fine-grained experts, sliced once.** Moshi is a dense model. Carlin turns it into a mixture of experts a
single time, at the start, by **slicing**, not by copying: each feed-forward layer of Moshi is cut into
**sixteen slices** along its intermediate dimension, by a deterministic split, and each slice becomes an
expert. A **learned router** is added in front of them. The model keeps Moshi's size, not three or four times
it. Slicing involves no training: it is done once, on the pilot's machine.

**In a fork of `moshi-finetune`.** The slicing, the router and the training of adapters on top of them live in
`moshi-finetune-qlora`, the pilot's public fork of Kyutai's `moshi-finetune`, which Carlin uses as a
dependency: Carlin does not write them a second time.

**At first, Moshi.** The router starts by activating all sixteen slices, each with a weight of one: added
together, the slices give back the original layer, so the blank mixture of experts behaves like Moshi, up to
rounding in the computation, without any training. A router that scaled its weights to add up to one would
shrink each layer sixteenfold instead. The router's starting state is fixed, with no random draw, so the
published weights stay reproducible bit for bit. A test checks the match with Moshi before the first night.

**All sixteen experts stay on.** The fork's measurements show that switching experts off breaks the model
unless it is massively retrained: Moshi's feed-forward layers are dense, and their SiLU activation, unlike
ReLU, leaves almost no intermediate neuron silent, so no slice can be dropped for free. In the short term,
Carlin therefore runs with **all sixteen experts on**, and the mixture of experts is **not a lever for
speed**: it gives the adapters their structure, one set per expert, and the experts room to specialise.
Switching experts off is a long-term possibility, which waits for that retraining.

**Nights train adapters per expert.** The base weights are quantised to 8 bits and stay frozen: the
attention layers sit on the card, the experts in RAM, as in the fork. Each night trains small low-rank
adapters, one set per expert, on top of that frozen base, as QLoRA does for a dense model and MixLoRA for LoRA
experts (see References). The router learns from the first night which experts
each input calls for, and the experts specialise, some toward the voice, some toward thinking: the voice
experts and thinking experts of the target shape are grown by the nights, not designed in advance. Splitting
a trained feed-forward layer into experts this way was studied by MoEfication and LLaMA-MoE (see
References).

**The grouping, computed on a generic corpus.** Which intermediate neurons go into which expert, the
**grouping**, will be computed later, on a generic corpus of conversations, French first with English as a
complement (section 1), whose licences are still to be checked, never on the pilot's own calls. Until then
the slices are contiguous ranges of neurons, the fork's default split. The method and its script are
published. Regrouping changes the experts, so the sticky notes trained before it do not carry over: a
rehabilitation rebuilds the know-how (section 9). The pilot's hypothesis, to be tested and not designed in:
the processing of the voice ends up in one expert that is always on, and the rest serves thinking.

## Where the experts live

The target, once the router can switch experts off without breaking the model:

- **Active experts on the GPU**: the experts the router is using sit in the 8 GB of VRAM.
- **Inactive experts in RAM**: the others wait in the 32 GB of RAM and move to the GPU when they are needed.
- **Voice experts are pinned on the GPU**: they serve the fast clock, which works in real time: Moshi
  handles audio in 80 ms frames, so each frame must be processed in less than 80 ms, which leaves no time to
  fetch an expert from RAM.
- **Thinking experts can be offloaded to RAM**: they serve the slow clock, which tolerates latency.

**Talking in the meantime, to verify.** The 8-bit base keeps its experts in RAM; while all sixteen stay on,
every frame would wait for all of them to reach the card. To talk in the meantime, Carlin could run a Moshi
quantised to 4 bits and held entirely on the card, possibly with Kyutai's Rust engine, at the cost of a little
precision. Whether it fits in the 8 GB of VRAM, keeps each frame under 80 ms and loses little enough is still
to be measured.

## Runtime engine

- **PyTorch, day and night**: the same stack runs Carlin by day and trains it by night, starting from
  Kyutai's Python code for Moshi and from the fork of `moshi-finetune`.
- **Not Ollama, not llama.cpp**: neither handles Moshi's multi-stream audio, and neither trains.
- **Expert placement is ours to write**: no existing engine runs a Moshi sliced into a mixture of
  experts, so pinning, offloading and moving experts between VRAM and RAM is our own code, in the fork or in
  Carlin.
- **Kyutai's Rust engine, to verify**: a candidate for talking in the meantime, with a 4-bit Moshi held
  entirely on the card (above), and an option if the fast clock lacks speed under PyTorch.

## Weight consolidation

**Weight consolidation.** Periodically, not every night, the adapters are folded into the weights: the 8-bit
base is dequantised to 16 bits in RAM, the adapters are merged into it, and the result is quantised back to 8
bits. The merged weights become the new frozen base, and the following nights train new adapters on top of
it. Weight consolidation is a change like a night: it is adopted only if it passes the morning exam (F6), and
the previous base and adapters are kept until it is (F7).

## How the experts specialise

- **Router balancing**: training keeps the load spread across the experts, so that none sits idle and none
  takes everything.
- **Guided, then free**: the first nights guide the routing, sending voice examples to some experts and
  thinking examples to others, to seed the split. Later nights let the router choose freely.
- **Morning measurements**: each morning, alongside the morning exam, the logs record:
  - **router statistics**: how often each expert is picked, and for which kind of input;
  - **expert drift**: how far each expert has moved from the slice of Moshi it started as;
  - **single-expert ablation**: what Carlin loses when one expert is switched off, which shows what that
    expert actually does.

These measurements show whether the experts are specialising; whether a night is adopted is still decided
by the morning exam (F6).
