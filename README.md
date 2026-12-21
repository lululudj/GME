<div align="center">

# GME · Ganglion Memory Extension

**How much waiting can we remove when a mixture-of-experts model exceeds RAM and VRAM?**

**English** · [简体中文](README.zh-CN.md) · [Research notes](RESEARCH.md) · [Benchmark challenge](benchmarks/CHALLENGE.en.md) · [Contributing](CONTRIBUTING.md)

</div>

GME measures out-of-core inference on consumer hardware. It tracks how long you wait for the first token, how fast subsequent tokens arrive, and what happens to output quality. In one experiment we saved **42.92 GiB** of storage and still saw **2.10% lower** decode throughput.

### [GME 30.0 research · First-state prediction and error recovery](benchmarks/gme30/README.md)

The student generated **102.02 tokens/s** with warm expert caches and passed **0/24** questions. This is a student throughput measurement, not a full DeepSeek speedup. Recalculate the five arms from [anonymous trials](benchmarks/gme30/trials.csv) with `python benchmarks/gme30/verify.py`.

## Download the research tools

[v0.1.1 preview](https://github.com/lululudj/GME/releases/tag/v0.1.1) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY.md)

Extract `gme-0.1.1.zip` and run `python gme.py` in its folder. The toolkit reproduces the statistics and converts single raw rows. The Linux/amd64 image runs the same analysis offline. Load the image archive from the release or pull it from [GHCR](https://github.com/users/lululudj/packages/container/package/gme).

~~~sh
docker pull ghcr.io/lululudj/gme:0.1.1
docker run --rm --network none ghcr.io/lululudj/gme:0.1.1
~~~

For offline installation, replace the pull with `docker load -i gme-0.1.1-linux-amd64.tar.gz`. For a single study, append `embedding` or `helix` to the run command. See [conversion and verification](CHANGELOG.md) for the raw row format and SHA-256 checks.

## Check the numbers in under a minute

From the repository root, use Python 3.10+ with the standard library. You can run all three commands without a GPU or model weights.

~~~sh
python benchmarks/embedding.py
python benchmarks/helix_pilot.py
python -m unittest discover -s tests -v
~~~

The first command recomputes the table below from [384 recorded intervals and 12 quiz items](benchmarks/embedding.json). The second replays the statistics for an earlier cache experiment. The tests cover sample integrity and the [row converter](src/embedding.py).

## GME 12.0 · Does a smaller model file decode faster?

| DeepSeek-V4.1-Flash-1017 | Size | Decode tok/s | First token s | P95 ms | Quiz |
|---|---:|---:|---:|---:|---:|
| Original UD-IQ1_S | 216.98 GiB | 3.1313 | 7.695 | 479.16 | 9/12 |
| Q2_K lookup table | 174.06 GiB | 3.0655 | 7.868 | 413.37 | 8/12 |

We changed only the per-layer token embedding table. It stores 768,022,850 rows. Reducing each row from 144 to 84 bytes cut total file size by 19.78%. The runtime fetches rows on demand, and the routed expert matrices stayed the same size. P95 improved while pooled throughput fell slightly.

The Windows runs used six CPU threads, a 9 GiB expert cache, up to one resident expert per layer on the GPU and predictive prefetch disabled. We started a fresh process for each run in compiled, original, original, compiled order. Each process generated 33 tokens for each of three prompts. Each condition contributed 192 intervals after the first token. P95 uses nearest rank. The separate quiz scores the highest first-step logit among A–D. A one-question difference on this small set cannot establish a general capability loss.

**What you can reproduce here.** The Python code recomputes statistics and demonstrates the conversion of one raw row. The full GME 12 runtime, whole-file converter and weights are outside this snapshot. The Windows source below implements the earlier prefetch experiment.

## Earlier experiments · Overlapping reads with compute

![Pooled prefetch gains for four configurations: 0.2%, 47.3%, 42.9%, and 43.4%](benchmarks/gain.svg)

| Model | GGUF | Capacity ratio | Off tok/s | On tok/s | Change |
|---|---:|---:|---:|---:|---:|
| Qwen3.6 35B | 18.35 GiB | 0.46× | 20.15 | 20.20 | +0.2% |
| Qwen3.6 35B | 45.89 GiB | 1.15× | 4.17 | 6.15 | +47.3% |
| Qwen3.6 35B | 50.29 GiB | 1.26× | 3.66 | 5.22 | +42.9% |
| DeepSeek V4 Flash IQ2_XXS | 80.76 GiB | 2.03× | 1.35 | 1.94 | +43.4% |

Each row compares the same weights on one machine. The capacity ratio divides GGUF bytes by RAM plus dedicated VRAM. These memory pools have separate allocation limits. Two rounds reversed the order of the modes. Output tokens matched within each pair. Each mode contributed 384 decode intervals per Qwen configuration and 62 for DeepSeek. The DeepSeek P95 fell from 1.21 to 0.73 seconds while its longest pause grew from 2.22 to 4.37 seconds. [Inspect individual rounds](benchmarks/capacity.csv).

The [GME 6.0 pilot](benchmarks/CHALLENGE.en.md) found 2.567 tok/s with exact caching and 2.562 with a predictor added. The two prompts favored opposite modes. More independent measurements would help.

## Build the Windows prefetch prototype

[Router callback](src/ds.cpp) → [bounded prefetch queue](src/reader.h) → Windows memory manager → CPU expert computation

The prototype targets a 43-layer configuration with 256 routed experts and six selections per layer. After observing a real route, it uses the gate, up and down matrix addresses to request pages with PrefetchVirtualMemory. Four workers share a queue of up to 24 entries. The operating system may still service page faults during computation.

### Build and verify from source

Install Visual Studio 2022 with Desktop development with C++, Git, Python 3.10+, CMake and Ninja on Windows x64. Open an **x64 Native Tools Command Prompt for VS 2022** at the root of a fresh checkout or extracted ZIP.

~~~bat
python tools\build_runtime.py
~~~

The [builder](tools/build_runtime.py) downloads a [pinned llama.cpp revision](https://github.com/Helldez/llama.cpp/commit/a2924f4af3d1e822cfc8ded194cc087c5f1b4e01), applies the [observer patch](patches/expert-observer.patch) and compiles the CPU libraries and runner. It stops if runtime already exists.

The [smoke test](tools/smoke.py) creates a temporary one-layer GGUF with 256 experts and six selections. It runs two actual decodes and checks equal gate visit counts, equal output bytes, zero baseline prefetch calls, positive enabled calls and zero API errors. Rerun with `python tools\smoke.py runtime\build\bin`. This checks execution only. Measure out-of-core performance separately.

### Run a compatible GGUF

Supply weights under models with separate gate, up and down expert tensors and single-token routing at layers 0 through 42. Weights and the Qwen runner are external. Both modes use the same CPU backend.

~~~bat
echo The capital of France is>prompt.txt
runtime\build\bin\gme.exe "%CD%\runtime\build\bin" "%CD%\models\deepseek.gguf" 0 < prompt.txt > baseline.txt
runtime\build\bin\gme.exe "%CD%\runtime\build\bin" "%CD%\models\deepseek.gguf" 1 < prompt.txt > prefetch.txt
~~~

Exit 11 means a missing callback, 12 means no eligible routes or no calls in enabled mode, and 13 means Windows reported prefetch errors. PREFETCH counts API calls. It cannot establish disk reads or residency.

Each input line starts a new request with up to 32 decoding steps. Compare the hexadecimal token pieces on P lines before pooling TIME intervals in milliseconds. DONE marks the request boundary. Divide 1,000 by the arithmetic mean of all intervals to get tokens per second.

## Help test a hypothesis

Can prefetch reduce the longest pauses without extra reads? [Submit a paired run](CONTRIBUTING.md) with the same model, machine and prompts. Include slower runs and failures. We also welcome synthetic converter tests and independent checks of the measurements.
