# GME — Ganglion Memory Extension

GME explores local inference of mixture-of-experts models whose weights exceed the combined nominal capacity of system RAM and dedicated VRAM. This release focuses on asynchronous expert-weight prefetch on Windows with NVMe-backed, memory-mapped weights.

## Results

| Model | Weights (GiB) | Capacity ratio | Prefetch off (token/s) | Prefetch on (token/s) | Gain |
|---|---:|---:|---:|---:|---:|
| Qwen3.6 35B | 18.35 | 0.46× | 20.15 | 20.20 | 0.2% |
| Qwen3.6 35B | 45.89 | 1.15× | 4.17 | 6.15 | 47.3% |
| Qwen3.6 35B | 50.29 | 1.26× | 3.66 | 5.22 | 42.9% |
| DeepSeek V4 Flash IQ2_XXS | 80.76 | 2.03× | 1.35 | 1.94 | 43.4% |

Each configuration was tested twice per mode with the execution order reversed. The Qwen runs share the same prompts and contain 384 timed decode steps per mode. DeepSeek uses a separate prompt and 62 steps per mode. Compared outputs matched token for token within each configuration.

Capacity ratio is GGUF size divided by nominal system RAM plus dedicated VRAM. Effective available memory is hardware- and workload-dependent. The 45.89 GiB sample showed gains of 23.2% and 74.0% across the two runs. DeepSeek's P95 decode interval improved from 1.21 s to 0.73 s while the longest interval increased from 2.22 s to 4.37 s. These measurements establish feasibility on one system. The threshold and performance on other systems remain open questions.

## Source and reproduction

The DeepSeek prototype uses a llama.cpp CPU callback on routed expert operations, reads actual expert IDs before matrix multiplication, and submits the gate, up and down weight ranges to a bounded Windows prefetch queue. All expert matrix calculations still run through the original CPU backend.

Build with MSVC against headers matching the modified llama.cpp runtime, then run the executable with the runtime library directory, GGUF path and mode (`0` for baseline or `1` for prefetch). Send the same single-line prompt to both modes. The prototype reports token bytes and decode intervals. The runtime must export `set_expert_callback` from its CPU backend. The [public patch](patches/expert-observer.patch) invokes phase 0 on worker zero before row grouping. The callback return value is ignored. Register once before decoding in a single process with one active context. The [build and test instructions](README.md#build-and-verify-from-source) cover the CPU-only path. Historical hardware and cache conditions must be reproduced separately.
## Embedding experiment / 嵌入表实验

[English overview](README.md) · [中文概览](README.zh-CN.md) · [Recorded observations](benchmarks/embedding.json)

### What changed

The measured input was a five-shard DeepSeek-V4.1-Flash-1017 UD-IQ1_S checkpoint. Only the per-layer token embedding changed. The first four files were shared. The fifth file occupies 60.08 GiB in the converted copy. Logical size counts all five files once for each configuration. The original and converted sets contain 232,979,608,420 and 186,898,237,420 bytes respectively.

Each 256-value row originally had eight IQ4_NL blocks. The [scalar implementation](src/embedding.py) demonstrates the mapping to a Q2_K block. It takes the extremes of each group of 16 values, clips their range by a factor of 0.855, and stores quantized scale and offset indices in a single byte per group. A row has 16 such bytes, 64 bytes of packed values and two half-precision factors. The prototype uses the [llama.cpp quantization layout](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/ggml-common.h). The Python reference may round differently from the local AVX2 converter. It cannot edit a GGUF file.

The native run sampled one row in 512 for reconstruction error. The relative L2 norm was 29.12% against the previously quantized embedding. This is a weight-space measurement. We also compared a shared expert representative with XOR residuals in a separate pilot. With Zstd and raw fallback, standalone blocks used 640,124,533 bytes and residuals with indices used 640,168,827 bytes. We dropped that variant.

### What the data supports

Three short generation tasks covered a siphon explanation, Python caching and English travel writing. Speed runs used greedy decoding. The independent multiple-choice screen used one step per item and did not evaluate long-form reasoning. The accompanying JSON includes timings and public quiz items only. It omits generation text, machine identifiers, private paths and full traces.

The observed change in throughput is small relative to variation between runs. Differences in generated tokens can change expert demand. A replication should alternate more rounds, control for memory pressure, and include a larger independent evaluation.

### 方法与限制

原版与编译版均有五个分片，前四片共享，只有第五片改变。每个版本单独计算逻辑大小。第五片从约 103 GiB 降到 60.08 GiB。每行 256 个值，原始表示为 8 个 IQ4_NL 块。新表示使用 16 字节的缩放与偏移索引、64 字节的二位数值及两个半精度系数。Python 参考实现按行演示，舍入可能与本地 AVX2 转换器不同，不能直接改写 GGUF。

每隔 512 行抽样得到相对 L2 误差 29.12%，对照是已经量化的原表。另一次专家聚类试验中，保留共享代表及异或残差比独立编码多占 44,294 字节，未采用。两项诊断均来自本地记录，没有附带权重样本。

速度测试采用贪心解码，覆盖虹吸、Python 缓存和英文旅行写作。小型选择题测试未覆盖长推理。速度变化小于部分轮次间的波动，建议独立复测时增加交叉轮数、控制内存压力，并使用更广的独立题集。
