<div align="center">

# GME · Ganglion Memory Extension

**当模型比内存和显存加起来还大，提前读取专家权重能快多少？**

[实验数据](benchmarks/capacity.csv)　·　[DeepSeek 源码](src/ds.cpp)　·　[预取队列](src/reader.h)　·　[English research notes](RESEARCH.md)

</div>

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

> [!IMPORTANT]
> 当前仓库提供 DeepSeek 预取原型和两类模型的汇总数据。编译与运行需要自行准备匹配的 llama.cpp 头文件、带专家回调的 Windows 运行库和兼容的 GGUF 权重。自定义后端补丁与 Qwen 测试程序尚未包含在仓库中。

### 1. 编译

在仓库根目录打开 **x64 Native Tools Command Prompt for VS**。以下示例假设匹配的 llama.cpp 源码位于同级目录。

```bat
cl /nologo /O2 /EHsc /std:c++17 /utf-8 /DNOMINMAX /I..\llama.cpp\include /I..\llama.cpp\ggml\include src\ds.cpp /Fe:gme.exe
```

### 2. 对比开关预取

将运行库放入 `runtime`，模型放入 `models`。示例中的文件名可按实际情况修改。两次测试使用同一份权重和输入。

```bat
echo The capital of France is>prompt.txt
gme.exe "%CD%\runtime" "%CD%\models\deepseek.gguf" 0 < prompt.txt > baseline.txt
gme.exe "%CD%\runtime" "%CD%\models\deepseek.gguf" 1 < prompt.txt > prefetch.txt
```

两种模式都需要 `ggml-cpu.dll` 导出 `set_expert_callback`。若程序返回退出码 `11`，请检查 CPU 后端的回调导出。

### 3. 核对输出

每行输入独立生成，最多执行 32 个解码步。先逐行比较两份结果中的 `P` 记录，再用 `TIME` 记录计算速度。

| 标记 | 含义 |
| :--- | :--- |
| `P` | 当前 token 对应的十六进制字节 |
| `TIME` | 相邻解码步的时间间隔，单位为毫秒 |
| `DONE` | 本次输入处理结束 |

**解码速度** = 1000 ÷ 所有 `TIME` 值的算术平均数。该指标排除了模型加载和首个 token 之前的等待。
