# Eyes, later: an optional vision module

Section 10 of the [specification](../../spec.md).

Vision comes in a second stage.

- **A separate, optional module**: the eyes are a module apart from the mixture of experts, which runs
  without them; they are never merged into the published blank mixture of experts (F19).
- **Feasibility first, with MoshiVis as it is**: the first trial uses MoshiVis, Kyutai's Moshi that talks
  about images, unchanged and for local use only. Its image encoder comes from PaliGemma 2 and falls under
  the Gemma terms of use, unlike the rest of its weights (CC-BY 4.0).
- **An openly licensed encoder before any publication**: if the trial works, that encoder is replaced by one
  under an open licence before anything that involves vision is published.
- **A video is a series of sampled images**: Carlin sees a video as images taken from it at intervals.
