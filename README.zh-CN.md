<div align="center">

# GME · Ganglion Memory Extension

**当模型放不进内存和显存，怎样减少用户等待的时间？**

[English](README.md) · **简体中文** · [参与贡献](CONTRIBUTING.md) · [公开比测](benchmarks/CHALLENGE.md)

</div>

GME 是研究消费级电脑如何运行超容量混合专家模型的实验项目。我们把模型文件大小、首词等待、连续生成速度和回答质量分开测量。一次真实实验中，嵌入表减少了 **42.92 GiB**，解码速度却下降了 **2.10%**。

### [GME 30.0 实验记录 · 首状态预测与错误恢复](benchmarks/gme30/README.zh-CN.md)

小模型在专家缓存预热后达到 **102.02 t/s**，但独立答题 **0/24** 通过。我们保留了五组对照的[匿名逐题记录](benchmarks/gme30/trials.csv)，可用 `python benchmarks/gme30/verify.py` 复算。这个速度不能代表完整 DeepSeek。

## 先复算一遍

[下载 v0.1.1 研究预览版](https://github.com/lululudj/GME/releases/tag/v0.1.1) · [更新记录](CHANGELOG.md) · [MIT 许可](LICENSE) · [第三方声明](THIRD_PARTY.md)

解压 `gme-0.1.1.zip`，在目录内运行 `python gme.py`。工具包提供统计复算和单行权重转换。Linux/amd64 用户还可以下载发布页的离线镜像，或从 [GHCR](https://github.com/users/lululudj/packages/container/package/gme) 拉取镜像。

```sh
docker pull ghcr.io/lululudj/gme:0.1.1
docker run --rm --network none ghcr.io/lululudj/gme:0.1.1
```

离线安装时，用 `docker load -i gme-0.1.1-linux-amd64.tar.gz` 替换第一条命令。在运行命令后加 `embedding` 或 `helix` 可单独复算一项。原始行转换和 SHA-256 校验方法见[更新记录](CHANGELOG.md)。

在仓库根目录用 Python 3.10 或以上版本运行以下命令。只需标准库，无需模型或 GPU。

```sh
python benchmarks/embedding.py
python benchmarks/helix_pilot.py
python -m unittest discover -s tests -v
```

## GME 12.0 · 缩小文件能加快生成吗？

| DeepSeek-V4.1-Flash-1017 | 总大小 | 解码 token/s | 首词秒 | P95 毫秒 | 四选一 |
|---|---:|---:|---:|---:|---:|
| 原始 UD-IQ1_S | 216.98 GiB | 3.1313 | 7.695 | 479.16 | 9/12 |
| 嵌入表改用 Q2_K | 174.06 GiB | 3.0655 | 7.868 | 413.37 | 8/12 |

仅转换按需查行的嵌入表，768,022,850 行从每行 144 字节改为 84 字节。路由专家保留原量化。模型总大小减少 19.78%，每步仍需执行专家计算。P95 有改善，平均吞吐略降。

在 Windows 单机上依次运行编译版、原版、原版、编译版。6 个 CPU 线程、9 GiB 专家缓存、GPU 每层最多承担 1 个已驻留专家、关闭预测预读。每轮三题各生成 33 个 token，每组共计 192 个首词后间隔。P95 取最近秩。另以 12 道自编题首步 A–D 中最高分选项计分。少答对一题无法推断总体智力下降比例。

[匿名观测数据和试题](benchmarks/embedding.json) · [单行转换参考实现](src/embedding.py) · [实验方法](RESEARCH.md)

公开的 Python 实现用于理解符号布局与复算统计。完整的 12.0 运行时、模型权重和整文件转换程序未包含在本仓库。下面的 Windows 原型来自较早的独立实验。

## 早期实验 · 读取与计算重叠

![GME 解码提速对照图。四组配置的两轮合计提速依次为 0.2%、47.3%、42.9% 和 43.4%。](benchmarks/gain.svg)

GME 是一个面向消费级电脑的 MoE 推理实验。模型每层选出专家后，GME 立即请求 Windows 将对应的权重页从 NVMe 读入内存，让读取与矩阵计算尽量重叠。

在同一台电脑上，**80.76 GiB 的 DeepSeek V4 Flash 从 1.35 提升到 1.94 token/s**。这组实验还揭示了一个容易被平均速度掩盖的问题。95% 的解码间隔缩短到 0.73 秒以内，但最久的一次等待达到了 4.37 秒。

## 超容量推理公开比测

[参加比测与查看规则](benchmarks/CHALLENGE.md) · [逐步耗时与复算脚本](benchmarks/helix_pilot.py)

**GME 6.0 · 216.98 GiB DeepSeek V4.1 Flash**　两道短题中，精确缓存组为 2.567 token/s，加入三螺旋预测后为 2.562 token/s。两题的快慢顺序相反，目前没有证据表明预测能稳定提高持续解码速度。欢迎提交同机、同权重的重复测试。

## 实测结果

图中空心圆代表单轮提速，绿色菱形代表两轮合计提速。表中速度单位为 token/s，数值越高，解码越快。

| 模型 | 权重大小 | 容量倍率 | 关闭预取 | 开启预取 | 提速 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Qwen3.6 35B | 18.35 GiB | 0.46× | 20.15 | 20.20 | +0.2% |
| Qwen3.6 35B | 45.89 GiB | 1.15× | 4.17 | 6.15 | **+47.3%** |
| Qwen3.6 35B | 50.29 GiB | 1.26× | 3.66 | 5.22 | **+42.9%** |
| DeepSeek V4 Flash · IQ2_XXS | 80.76 GiB | 2.03× | 1.35 | 1.94 | **+43.4%** |

容量倍率取 GGUF 文件大小除以系统内存与独立显存之和。两类内存各自有分配限制，这个比值只描述模型规模与硬件容量的关系。

<details>
<summary><b>如何读这组数据？</b>　实验设计、波动与局限</summary>

- 每种配置各测两轮，第二轮交换开启和关闭预取的顺序。速度按总解码步数除以总解码时间计算，提速按未舍入的速度计算。
- 三组 Qwen 使用相同题目，每种模式共 384 个解码步。DeepSeek 单独测试，每种模式共 62 个解码步。同一配置开关预取的生成序列逐 token 一致。
- 45.89 GiB 组的两轮提速分别为 23.2% 和 74.0%。系统缓存、模型精度与架构都会影响结果。四组样本尚不足以确定预取开始获益的容量阈值。
- DeepSeek 的 P95 解码间隔从 1.21 秒降至 0.73 秒，最长间隔从 2.22 秒升至 4.37 秒。后续实验将关注这些长停顿出现时的读盘与缺页情况。

</details>

## 一个 token 的权重如何到达 CPU

| 阶段 | GME 做了什么 |
| :--- | :--- |
| **路由** | 从 CPU 后端回调取得本层实际选中的专家编号。DeepSeek 原型覆盖 43 层，每层从 256 个路由专家中选出 6 个。 |
| **定位** | 记录 gate、up、down 三个矩阵的基址与步长。地址齐备后，分别计算每个专家对应的三个内存区间。 |
| **预取** | 4 个后台线程通过 `PrefetchVirtualMemory` 提交读页请求。队列最多保留 24 项，短期重复访问会跳过预取。 |
| **计算** | 原 CPU 后端继续执行专家矩阵运算。页面尚未就绪时，访问权重仍可能产生等待。 |

## 运行 DeepSeek 原型

### 1. 从源码构建并验证

在 Windows x64 上安装 VS 2022 的 C++ 桌面开发工具、Git、Python 3.10+、CMake 和 Ninja。在全新解压的项目根目录打开 **x64 Native Tools Command Prompt for VS 2022**。

~~~bat
python tools\build_runtime.py
~~~

[构建脚本](tools/build_runtime.py)联网下载[固定版本的 llama.cpp](https://github.com/Helldez/llama.cpp/commit/a2924f4af3d1e822cfc8ded194cc087c5f1b4e01)，应用[专家回调补丁](patches/expert-observer.patch)，编译 CPU 运行库和程序。已有 runtime 目录时会停止，避免覆盖文件。

[自测](tools/smoke.py)临时生成一个单层、256 个专家、每次选 6 个的 GGUF，分别关闭和开启预取执行真实解码。只有门控访问次数及输出字节一致、基线零预取、实验组有预取且系统调用无报错才通过。可用 `python tools\smoke.py runtime\build\bin` 重跑。该测试验证执行路径，不衡量超容量加速。

### 2. 使用自己的 GGUF

将兼容权重放入 models。需要独立的 gate、up、down 专家张量，支持第 0 至 42 层的单 token 路由。这个版本未附带权重和 Qwen 测试程序。两组使用同一输入和同一套 CPU 运行库。

~~~bat
echo The capital of France is>prompt.txt
runtime\build\bin\gme.exe "%CD%\runtime\build\bin" "%CD%\models\deepseek.gguf" 0 < prompt.txt > baseline.txt
runtime\build\bin\gme.exe "%CD%\runtime\build\bin" "%CD%\models\deepseek.gguf" 1 < prompt.txt > prefetch.txt
~~~

退出码 11 表示缺少回调，12 表示未观察到有效路由或开启后没有预取，13 表示预取调用失败。PREFETCH 统计调用次数，无法证明磁盘读取量或页面已驻留。

两种模式都需要 `ggml-cpu.dll` 导出 `set_expert_callback`。若程序返回退出码 `11`，请检查 CPU 后端的回调导出。

### 3. 核对输出

每行输入独立生成，最多执行 32 个解码步。先逐行比较两份结果中的 `P` 记录，再用 `TIME` 记录计算速度。

| 标记 | 含义 |
| :--- | :--- |
| `P` | 当前 token 对应的十六进制字节 |
| `TIME` | 相邻解码步的时间间隔，单位为毫秒 |
| `DONE` | 本次输入处理结束 |

**解码速度** = 1000 ÷ 所有 `TIME` 值的算术平均数。该指标排除了模型加载和首个 token 之前的等待。
