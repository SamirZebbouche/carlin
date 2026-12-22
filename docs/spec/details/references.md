# 16. References

Section 16 of the [specification](../../spec.md).

Ideas are taken from these projects and papers; **no code and no text** is copied from them, whatever their
licence. What a reading of Gustav and opentruffle suggests for Carlin is in [prior art](../../prior-art.md).

- **Gustav**: a self-learning local AI with a wake/sleep cycle and a regression gate on its LoRA adapters.
  <https://github.com/gut-engel/gustav>
- **opentruffle**: a private, always-on AI that turns the day's corrections into nightly fine-tuning,
  promoted only after evaluation. Licensed AGPL-3.0. <https://github.com/cgaspart/opentruffle>
- **MoshiRAG**: asynchronous knowledge retrieval for a full-duplex speech model (arXiv 2604.12928); its
  README notes that delays beyond three seconds hurt the answers (section 10).
  <https://github.com/kyutai-labs/moshi-rag>
- **MoshiVis**, by Kyutai: Moshi conversing about images (arXiv 2503.15633). Its weights are CC-BY 4.0,
  except its image encoder, taken from PaliGemma 2 (arXiv 2412.03555), which falls under the Gemma terms of
  use (section 10). <https://github.com/kyutai-labs/moshivis>, Gemma terms at
  <https://ai.google.dev/gemma/terms>
- **AmphionLive**: an open full-duplex voice agent with a fast spoken frontend and a slower background
  agent (arXiv 2612.13684). <https://github.com/AmphionTeam/AmphionLive>
- **"Learning through Discernment: when a small language model learns from user feedback on the job, and
  when it decays"** (arXiv 2611.23716): the polite-thanks trap behind section 5.
  <https://arxiv.org/abs/2611.23716>
- **Moshi**, by **Kyutai**: the full-duplex speech-to-speech model Carlin's mixture of experts is made from
  (section 11). Its
  weights are licensed CC-BY 4.0, which requires crediting Kyutai. Its repository also holds Kyutai's Rust
  engine (section 10). <https://github.com/kyutai-labs/moshi>, weights at
  <https://huggingface.co/kyutai/moshiko-pytorch-bf16>
- **Kyutai's text-to-speech voices**: the collection of voices for Kyutai's text-to-speech models, each set
  under its own licence, among which Carlin's voice is chosen (section 8).
  <https://huggingface.co/kyutai/tts-voices>
- **CML-TTS**: the speech dataset Carlin's voice comes from, speaker 12080 of its French part, licensed
  CC BY 4.0, which requires crediting it (section 8). <https://openslr.org/146/>
- **moshi-finetune**, by Kyutai: LoRA fine-tuning for Moshi, the base of the fork Carlin uses.
  <https://github.com/kyutai-labs/moshi-finetune>
- **moshi-finetune-qlora**: the pilot's public fork of `moshi-finetune`, under the Apache 2.0 licence: the
  slicing into sixteen experts, the learned router and the adapters on an 8-bit base, with the
  measurements behind section 10. Carlin uses it as a dependency.
- **pyannote.audio**: an open-source toolkit for speaker diarisation, the idea for much later of section 15.
  <https://github.com/pyannote/pyannote-audio>
- **PoisonGPT**, by Mithril Security (2023): a tampered open model uploaded to Hugging Face under a name
  imitating its original publisher, behind the four guarantees of section 10.
  <https://blog.mithrilsecurity.io/poisongpt-how-we-hid-a-lobotomized-llm-on-hugging-face-to-spread-fake-news/>
- **safetensors**, by Hugging Face: a weight format that runs no code when loaded (section 10).
  <https://github.com/huggingface/safetensors>
- **"Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints"** (Komatsuzaki et al., arXiv
  2212.05055, 2022): turning a dense model into a mixture of experts by copying its layers, the approach set
  aside for slicing (section 10). <https://arxiv.org/abs/2212.05055>
- **"MoEfication: Transformer Feed-forward Layers are Mixtures of Experts"** (Zhang et al., arXiv 2110.01786,
  2021): splitting a trained feed-forward layer into experts along its intermediate dimension (section 10).
  <https://arxiv.org/abs/2110.01786>
- **"LLaMA-MoE: Building Mixture-of-Experts from LLaMA with Continual Pre-training"** (Zhu et al., arXiv
  2406.16554, 2024): the same split applied to a large language model (section 10).
  <https://arxiv.org/abs/2406.16554>
- **"QLoRA: Efficient Finetuning of Quantized LLMs"** (Dettmers et al., arXiv 2305.14314, 2023): adapters
  trained on a frozen 4-bit base. <https://arxiv.org/abs/2305.14314>
- **"MixLoRA: Enhancing Large Language Models Fine-Tuning with LoRA-based Mixture of Experts"** (Li et al.,
  arXiv 2404.15159, 2024): LoRA experts with a router and a load-balancing loss.
  <https://arxiv.org/abs/2404.15159>
- **Albert Bandura, *Moral Disengagement: How People Do Harm and Live with Themselves*** (Worth Publishers,
  2016): why values change only in the open (section 2).
- **Patrick Butlin, Robert Long et al., "Consciousness in Artificial Intelligence: Insights from the Science
  of Consciousness"** (arXiv 2308.08708, 2023): the indicator properties of section 12.
  <https://arxiv.org/abs/2308.08708>
- **Sebastian Leitner, *So lernt man lernen*** (Herder, 1972): spaced repetition with boxes, behind how
  much a correction counts (section 4).
- **Edmund L. Gettier, "Is Justified True Belief Knowledge?"** (Analysis 23(6), 121–123, 1963): being right
  by luck is not knowing (section 6). <https://doi.org/10.1093/analys/23.6.121>
- **Bertrand Russell, "Is There a God?"** (written in 1952, first published in his *Collected Papers*,
  vol. 11, 1997): the teapot, and the burden of proof (section 6).
- **Karl Popper, *The Logic of Scientific Discovery*** (1959; *Logik der Forschung*, 1934): falsifiability
  (section 6).
- **Marcus E. Raichle et al., "A default mode of brain function"** (PNAS 98(2), 676–682, 2001): the brain's
  activity when no task holds it, behind waking thought (section 7). <https://doi.org/10.1073/pnas.98.2.676>
- **Pierre-Yves Oudeyer and Frédéric Kaplan, "What is intrinsic motivation? A typology of computational
  approaches"** (Frontiers in Neurorobotics 1:6, 2007): curiosity as a drive from within (section 7).
  <https://doi.org/10.3389/neuro.12.006.2007>
- **Tore A. Nielsen et al., "Immediate and delayed incorporations of events into dreams: further replication
  and implications for dream function"** (Journal of Sleep Research 13, 327–336, 2004): the dream-lag effect
  (section 8).
- **J. Allan Hobson and Robert W. McCarley, "The brain as a dream state generator: an activation-synthesis
  hypothesis of the dream process"** (American Journal of Psychiatry 134(12), 1335–1348, 1977): the dream as a
  story made out of the activity of sleep (section 8). <https://doi.org/10.1176/ajp.134.12.1335>
- **Edmond Goblot, "Le souvenir des rêves"** (Revue philosophique 42, 288–290, 1896): the dream composed at
  the moment of waking (section 8).
- **Björn Rasch et al., "Odor cues during slow-wave sleep prompt declarative memory consolidation"**
  (Science 315, 1426–1429, 2007): targeted memory reactivation, behind the whispered theme (section 8).
