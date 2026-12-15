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

Build with MSVC against headers matching the modified llama.cpp runtime, then run the executable with the runtime library directory, GGUF path and mode (`0` for baseline or `1` for prefetch). Send the same single-line prompt to both modes. The prototype reports token bytes and decode intervals. The runtime must export `set_expert_callback` from its CPU backend. This source snapshot requires a customized runtime build.
