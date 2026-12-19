# Changelog · 更新记录

## v0.1.1 · Windows CPU prefetch / Windows CPU 预取实验

Extract `gme-0.1.1.zip` and run `python tools\build_runtime.py` from an x64 Native Tools prompt for VS 2022. Install Git, Python 3.10+, CMake and Ninja first. The script fetches pinned llama.cpp sources, applies the included observer patch and compares two real CPU decodes on a generated tiny MoE GGUF. The test checks output bytes and Windows prefetch calls. Large-model throughput requires separate measurements with compatible weights. The Linux image remains an offline analysis tool.

解压 `gme-0.1.1.zip`，在 VS 2022 x64 开发者命令行运行 `python tools\build_runtime.py`。需预装 Git、Python 3.10+、CMake 和 Ninja。脚本联网拉取固定版本的 llama.cpp，应用包内补丁并用自动生成的小型 MoE 模型执行两组 CPU 推理，检查输出字节和预取调用。大模型速度需另备兼容权重实测。Linux 镜像仅用于离线分析。

Verify the ZIP with `sha256sum -c SHA256SUMS --ignore-missing` in the download folder. 在下载目录校验文件后再解压。

## v0.1.0 · Research preview / 研究预览版

This first public toolkit release brings together two experiments on running mixture-of-experts models beyond local memory capacity. The version numbers 6.0 and 12.0 in the papers and data identify experiments. The software version is 0.1.0.

- Run `python gme.py` with Python 3.10+ to recalculate both studies offline. No downloads or GPU required.
- Inspect 384 inter-token intervals and 12 quiz items from the embedding study, plus 144 intervals from the cache pilot.
- Convert a single 144-byte IQ4_NL row to 84-byte Q2_K with `python gme.py convert-row input.raw output.raw`. This conversion is lossy. It does not accept GGUF files.
- The ZIP contains the tools, tests, documentation, data and the Windows prefetch prototype source. The Linux/amd64 container includes just the CPU tools and their inputs. Model weights, a chat application and the custom inference runtime are outside this preview.

首个公开工具包收录超容量 MoE 推理研究的两组实验。6.0 和 12.0 是实验编号，工具版本为 0.1.0。

- 使用 Python 3.10 或以上版本运行 `python gme.py`，即可离线复算两组数据，无需下载模型或使用 GPU。
- 嵌入表实验包含 384 个解码间隔和 12 道试题，缓存实验另含 144 个间隔。
- `python gme.py convert-row input.raw output.raw` 将一个 144 字节 IQ4_NL 原始行有损转换为 84 字节 Q2_K 行。请勿传入 GGUF 文件。
- ZIP 收录工具、测试、双语文档、数据和 Windows 预取原型源码。Linux/amd64 镜像收录 CPU 工具及其输入。此版本不含模型权重、聊天程序或定制推理运行库。

### Downloads / 下载

| Asset | Use / 用法 |
|---|---|
| `gme-0.1.0.zip` | Extract and run `python gme.py` inside the folder / 解压后进入目录运行 |
| `gme-0.1.0-linux-amd64.tar.gz` | `docker load -i gme-0.1.0-linux-amd64.tar.gz` |
| `SHA256SUMS` | `sha256sum -c SHA256SUMS` or `Get-FileHash .\gme-0.1.0.zip -Algorithm SHA256` |

After loading the archive, run / 导入镜像后运行

```sh
docker run --rm --network none ghcr.io/lululudj/gme:0.1.0
```
