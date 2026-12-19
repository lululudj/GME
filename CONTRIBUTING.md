# Contributing to GME · 参与贡献

## Run the checks / 本地检查

From the repository root with Python 3.10 or newer / 在仓库根目录使用 Python 3.10 或更高版本运行

```sh
python -m unittest discover -s tests -v
python benchmarks/embedding.py
python benchmarks/helix_pilot.py
```

The Python tools use only the standard library. For a change to the converter, add a synthetic input and expected output. For a measurement change, explain the timing boundary and rerun both summaries.

Python 工具只依赖标准库。修改转换逻辑时，请提供合成输入和预期输出。修改计时统计时，请说明计时边界，并重新运行两个复算脚本。

## Reproduce a benchmark / 复测

Submit a report and an anonymized CSV under `benchmarks/results/` in a pull request. Use the [protocol](benchmarks/CHALLENGE.md). Keep model file hashes, quantization, hardware class, thread count, context, offload, template and decoding settings fixed within a pair. Separate single-machine and distributed results. Report a failed baseline as a failure. Include the commit tested and any external patches.

请通过 PR 在 `benchmarks/results/` 下提交报告和匿名 CSV，遵循[比测协议](benchmarks/CHALLENGE.md)。同一组固定模型哈希、量化、硬件类别、线程、上下文、卸载、模板及解码配置。单机和多机分开报告。基线失败要注明。附测试提交版本和外部补丁说明。

### Timing CSV / 计时表

```csv
run,prompt_id,mode,cache_state,ttft_ms,output_tokens,interval_index,interval_ms,output_sha256
```

One row per gap after the first token. Hash a public benchmark's generated token IDs using a documented serialization. Separate configurations producing different sequences and evaluate quality. Use public or synthetic prompts only.

首个 token 后每个间隔一行。请说明公开测试输出的 token ID 如何序列化并计算摘要。生成序列不同的配置单独报告质量。只用公开或合成题目。

## Review before publishing / 发布前检查

- Include the smallest reproducible case and separate measured from simulated values. Keep regressions in the report.
- Omit model weights, private prompts, raw logs, credentials, usernames, hostnames, device identifiers, network addresses and absolute paths. Inspect the staged diff manually.
- 给出最小可复现案例，实测与模拟分开，保留负面结果。
- 不上传模型权重、私人对话、原始日志、凭据、用户名、设备名、设备标识、网络地址或绝对路径。提交前手工复查差异。
