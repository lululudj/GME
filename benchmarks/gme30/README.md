# GME 30.0 · Can a small model recover after a bad start?

**The joint model generated 102.02 tokens/s with warm expert caches and passed 0 of 24 questions.** With an empty application expert cache it generated 68.33 tokens/s and returned identical token sequences. This experiment missed the target of 15 tokens/s at preserved quality. These speeds describe a student using selected original experts. They do not measure full DeepSeek throughput.

[中文实验记录](README.zh-CN.md) · [Anonymous trials](trials.csv) · [Model and loss](student.py)

## Recalculate the table

Run `python benchmarks/gme30/verify.py` from the repository root with Python 3.10+. This uses only the standard library. Each row of the CSV describes one question in one arm. No model weights or user prompts are required.

| Arm | Passed | First token matched | Clean prefix | Seen error | New error | Warm tokens/s |
|---|---:|---:|---:|---:|---:|---:|
| Small | 1/24 | 4/24 | 5/9 | 1/9 | 4/9 | 104.46 |
| Expanded | 1/24 | 4/24 | 5/9 | 3/9 | 3/9 | 93.39 |
| First state | 0/24 | 6/24 | 4/9 | 0/9 | 0/9 | 99.96 |
| Recovery | 0/24 | 4/24 | 5/9 | 5/9 | 4/9 | 100.86 |
| Joint | 0/24 | 6/24 | 4/9 | 3/9 | 3/9 | 102.02 |

## What changed

- **Small → expanded.** Captures grew from 12 to 36 training prompts and from 252 to 499 positions. Another 36 archived sequences provided token targets only. Each capture recorded 40 pre-expert vectors of width 5,120 and logits for 129,280 tokens from the downloaded DeepSeek-V4.1-Flash-1017 UD-IQ1_S GGUF. The base student learns 96 projected coordinates per layer. Original weights stay frozen.
- **First state.** Predict the final layer's 5,120-dimensional pre-expert vector at the first prediction, feed it back with exponential decay, and triple the first-token loss. Across ten held-out prompts the joint model scored 0.779 mean cosine, compared with 0.675 for mismatched pairs. Only four predictions ranked their own target first among ten. Similarity alone misses shared structure.
- **Recovery.** On alternating epochs replace the first token with ID 42, supervising positions 1–4 against the original continuation. The inference test forces either the reference first token, ID 42, or unseen corruption ID 314 and then generates freely. Scores count exact matches of the next three tokens for the nine sufficiently long references. The CSV also tracks the next token alone in novel1. This probe does not detect or retract the first error.
- **Joint.** Combine both interventions. All arms used a fixed seed, 32 epochs, AdamW and a frozen normalized full vocabulary head. The larger set also changes the number of optimization steps. Single runs and nine recovery cases cannot establish a robust effect.

## Measurement limits

The first 18 questions reuse a prior baseline. Six new held-out questions use fresh teacher outputs. The teacher passed 17/18 and 6/6 respectively. All student arms passed 0/6 new questions. First-token agreement uses exact IDs. Full answers use task-specific checks, including SQL and Python structure, required concepts and exact short answers. One teacher answer was numerically correct but failed formatting. Warm runs preloaded selected experts without giving the student reference answers. Rates divide total generated tokens by total request seconds, including first-token latency and excluding initialization. The joint run hit the 48-token limit once. The cold run resets the application cache only.

The public package supports metric recalculation and inspection of the architecture. The local feature extractor, raw activations, teacher logits, text, checkpoints and machine logs are excluded. The optional PyTorch module expects precomputed features and a frozen head. It cannot reproduce training on its own. GME 30.0 is a research iteration, independent of the package version.
