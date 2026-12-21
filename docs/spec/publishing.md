# Publishing the blank mixture of experts

Section 10 of the [specification](../spec.md).

> **Only the blank mixture of experts is ever published**: invariant [F19](../spec.md#publishing).

A published derivative of a known model can be tampered with and passed off as the original, as the
PoisonGPT demonstration showed (see References). Four guarantees stand against that:

1. **Reproducible**: the slicing script is public, in the fork of `moshi-finetune`. Anyone can rebuild the
   mixture of experts from the official Moshi and get exactly the same weights, bit for bit: the split is
   deterministic and the router's starting state is fixed.
2. **Verifiable**: the SHA-256 fingerprints of the weights and the exact version of Moshi they come from are
   published with them.
3. **Safe to load**: the weights are in the safetensors format, which runs no code when it is loaded.
4. **Honest about what it is**: it is published under the pilot's own name, never under a name that imitates
   Kyutai. Its model card says that it is a derivative of Moshi, what was done to it and what was not, and
   that at first it answers like Moshi, up to rounding.
