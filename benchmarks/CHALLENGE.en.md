# Out-of-core inference challenge

[简体中文](CHALLENGE.md) · [Submission format](../CONTRIBUTING.md)

Can your system improve sustained generation when the model exceeds available memory? We welcome repeatable comparisons. There is no cross-system ranking yet.

## Protocol v0.1

1. Fix the hardware, model hash, quantization, context, GPU layers, thread count, prompt template and sampling. Document memory limits, swap, storage, GPU and software revisions. Count unified memory once.
2. Use a single request and greedy decoding for 128 tokens per prompt. Record early EOS. Disable cross-request prefix reuse or submit it as a separate condition. Use the same original prompts across languages.
   - 请分步骤解释日食形成的条件与过程。
   - 用 Python 实现插入排序并逐行说明时间复杂度。
3. Warm up once. Run at least six rounds, alternating the order of the two modes. Report cold starts separately and describe page-cache handling. Include time to first token, every subsequent interval, peak memory, actual reads, output hashes and failures.
4. Divide GGUF bytes by RAM plus dedicated VRAM for the capacity ratio. Separately label artificial budgets. Divide total intervals by their total seconds for throughput. Report the relative change and P95. If output differs, evaluate quality separately. If a baseline fails, leave speedup undefined.

The proposed Qwen3-Next-80B-A3B Q4_K_M comparison between llama.cpp, [SLIM-ARC](https://github.com/Nexa-Language/SLIM-ARC) and GME remains open. Other models are welcome in separate groups.

## Earlier pilot

GME 6.0 used DeepSeek-V4.1-Flash-1017 UD-IQ1_S on Windows with eight CPU threads, twelve GPU layers and four prefetch workers. A warm-up primed an exact prefix cache. The first 20 positions could reuse a result only for identical input bytes and expert IDs. The two prompts covered solar eclipses and insertion sort. Each mode generated 25 tokens per prompt, with the run order reversed on the second prompt. The outputs matched across modes.

| Mode | Eclipse tok/s | Sort tok/s | Pooled tok/s | First token s | P95 ms |
|---|---:|---:|---:|---:|---:|
| GME | 1.593 | 1.958 | 1.757 | 16.343 | 719.1 |
| Exact cache | 3.153 | 2.164 | 2.567 | 10.176 | 529.8 |
| Cache + trihelix | 2.411 | 2.734 | 2.562 | 6.666 | 519.7 |

The predictor started after the first token. It proposed experts for the next three layers every four layers. Of 1,296 proposals, 702 matched the route and 749 led to prefetch submissions. The direction of the speed difference changed between prompts. This two-prompt pilot predates the protocol. Recalculate all 144 intervals with `python benchmarks/helix_pilot.py`.
