[English](README.en.md) | **简体中文**

# 二维 Ising 蒙特卡洛实验

这是一个用于二维 Ising 模型的交互式数值实验室。真正的蒙特卡洛模拟在 Python 中运行（由 numba 编译的 Metropolis 与 Wolff 内核），并由一个网页驱动：手动翻转单个自旋、观察相变的实时发生、测量带可靠误差棒的关联函数、对临界构型做粗粒化，以及通过共形映射观察临界构型。页面上显示的每一个数字都来自真实的模拟，并与精确结果（Onsager、Kaufman、McCoy–Wu）核对。

> **在线演示（纯静态，浏览器内直接运行）：** <https://wu-kuan-yee.github.io/2d_ising_lattice_demo/> —— 打开网页即可操作，无需安装 Python。它包含全部五个交互场景：实时模拟在浏览器中用 JavaScript 计算（晶格最大 256×256），关联函数展示随仓库附带的高统计量预计算表格；完整功能（更大的晶格、完整误差分析、服务器端导出）请按下面的步骤在本地运行 Python 版。

![T = 1.1 Tc 与 T = Tc 的构型，以及它们在 Möbius 映射 w = 1/(z0 − z) 下的像](docs/images/conformal_comparison.png)

*1024 × 1024 格点在 $T_c$ 之上（上）与 $T_c$ 处（下）的平衡构型，每幅图都与其在 Möbius 映射 $w = 1/(z_0-z)$ 下的像并排展示。在 $T_c$ 之上，有限的关联长度被一个依赖位置的因子拉伸；在 $T_c$ 处，结构出现在每一个尺度上。*

**目录：**
[快速开始](#快速开始) ·
[五个场景](#五个场景) ·
[数值是如何得到的](#数值是如何得到的) ·
[共形图景](#共形图景) ·
[无需浏览器的批量实验](#无需浏览器的批量实验) ·
[验证](#验证) ·
[数据文件](#数据文件) ·
[开发](#开发) ·
[参考文献](#参考文献)

## 模型与约定

$$
s_i=\pm1,\qquad H=-J\sum_{\langle ij\rangle}s_i s_j,\qquad P[s]=\frac{e^{-H/k_BT}}{Z},\qquad J=k_B=1,\qquad T_c=\frac{2}{\ln(1+\sqrt2)}\approx 2.2692 .
$$

格点是正方格点，大小为 $L\times L$（或 $L\times M$ 的矩形），采用最近邻耦合、零外场，边界为周期（默认）或自由边界。$T_c$ 是无限大格点的临界温度。在有限格点上不存在奇异性，因此页面会把无限大格点的精确曲线与测量点分开绘制。距离以格点间距为单位。

## 快速开始

你需要 Python ≥ 3.10 以及较新的网页浏览器。下面所有命令都在仓库根目录下运行。

```bash
git clone https://github.com/Wu-Kuan-Yee/2d_ising_lattice_demo.git && cd 2d_ising_lattice_demo
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
ising-lab                                              # 或者：python -m server.app
```

然后打开 <http://127.0.0.1:8000>。页面右上角提供 **English / 中文** 语言切换（默认跟随浏览器语言，所选语言会被记住）。首次启动会编译 numba 内核，需要几秒钟；此后内核会被缓存。本实验室在 Linux 上开发和测试。它只是纯 Python 加 numba，应该也能在 macOS 和 Windows 上运行，但尚未测试。

| 选项 | 含义 |
| --- | --- |
| `--L 512` | 实时模拟的初始格点大小（默认 256） |
| `--T 2.5` | 初始温度（默认 $T_c$） |
| `--port 8000` | 端口 |
| `--host 0.0.0.0` | 同时向其他机器提供服务；例如在工作站上运行，再在投影仪旁的笔记本电脑上打开页面。服务器没有身份验证，因此只应在可信网络中这样做。 |

由于 plotly.js 已随仓库内置（vendored），页面可以离线工作。实时链运行在独立进程中，并由连接到服务器的每个浏览器共享。

## 五个场景

顶部的状态栏始终描述当前的实时马尔可夫链：
- 温度、格点大小、算法；
- 蒙特卡洛时钟；
- 当前每格点能量 $e$ 与磁化强度 $m$；
- 阶段：**平衡化** 或 **采样**。

统计量（平均值、直方图、$G(r)$）只在采样阶段累积。当你判断链已经达到平衡后，按下 *开始采样* 即可进入采样阶段。只要改变 $T$、$L$、随机种子或初始状态，链就会回到平衡化阶段并清空统计量。

<table>
<tr><td width="50%"><img src="docs/images/scene1_single_flip.png" alt="场景 1：一个 10 x 10 格点，最近一次 Metropolis 步被高亮"></td>
<td><b>1 · 格点与单次翻转。</b> 一个小格点，最大 64 × 64。单击某个格点或按下 <i>单次 Metropolis 更新</i>：该格点及其邻居会被高亮，页面会打印局域场、ΔE = 2 s<sub>i</sub>h<sub>i</sub>、接受概率 min(1, e<sup>−ΔE/T</sup>) 以及做出决定的随机数。你也可以运行 10 步或 100 步，或者整轮扫描。 <i>展示：</i> 构型、局域相互作用、Boltzmann 权重，以及什么是马尔可夫链更新。</td></tr>
<tr><td><img src="docs/images/scene2_phase.png" alt="场景 2：Tc 处的实时 512 x 512 格点，附带时间序列、磁化强度直方图与 Onsager 曲线"></td>
<td><b>2 · 温度与相变。</b> 一个实时格点，最大 2048²。用滑块或 T<sub>c</sub> 预设设置温度，并选择 Metropolis 或 Wolff、随机种子、初始状态与边界。可以开始、暂停、单步、保存或加载构型。绘图内容：m 与 e 的时间序列、m 的分布、带自相关修正误差的 ⟨e⟩ 与 ⟨|m|⟩，以及精确的 Onsager 曲线。三个快照槽位让你并排比较构型。 <i>展示：</i> 有序、无序、临界涨落与有限尺寸圆滑化。</td></tr>
<tr><td><img src="docs/images/scene3_correlation.png" alt="场景 3：Tc 处双对数坐标下的 G(r)，包含实时与预计算数据以及拟合"></td>
<td><b>3 · 关联函数。</b> 沿格点轴方向的 G(r) = ⟨s(x)s(x+r)⟩ − ⟨s⟩²，由平衡样本累积并用 jackknife 误差估计。可选线性、半对数或双对数坐标轴；在自选窗口内做指数或幂律拟合；参考线 r<sup>−1/4</sup> 以及带精确 ξ(T) 的精确渐近形式；叠加预计算的高统计量表格。 <i>展示：</i> 关联长度在趋近 T<sub>c</sub> 时增长，当 a ≪ r ≪ L 时表现为幂律 r<sup>−2Δ<sub>σ</sub></sup>（Δ<sub>σ</sub> = 1/8），以及在 r ~ L/2 附近的有限尺寸弯曲。</td></tr>
<tr><td><img src="docs/images/scene4_coarse.png" alt="场景 4：一个临界构型、一个放大的局部裁剪图，以及反复多数规则块自旋"></td>
<td><b>4 · 标度与粗粒化。</b> 对实时或已保存的构型做局部放大裁剪（把子方块放大到全尺寸）以及多数规则块自旋（b = 2, 3, 4，最多重复 3 次）。 <i>展示：</i> T<sub>c</sub> 处的标度不变性，以及在偏离 T<sub>c</sub> 时可见的关联长度之对比。这里的粗粒化是重整化群背后的直觉，而不是实际计算的 RG 流。</td></tr>
<tr><td><img src="docs/images/scene5_conformal.png" alt="场景 5：Tc 处的 1024 x 1024 临界构型及其在 w = 1/(z0 - z) 下的像"></td>
<td><b>5 · 共形映射。</b> 正方形及其在共形映射下的像：
<ul>
<li>Möbius 映射 w = 1/(z<sub>0</sub> − z)，它给出经典的“带缺口的半圆盘”图像；</li>
<li>z<sup>p</sup>；</li>
<li>e<sup>sz</sup>；</li>
<li>圆盘自同构。</li>
</ul>
映射参数由滑块控制，图像会实时重绘并采用亚像素平均。选项包括：叠加格点网格、按 |f′| 着色。可导出成对图像和 2 × 2 对比的全分辨率 PNG，每张图附一份 JSON 记录。 <i>展示：</i> 共形映射带来的依赖位置的局域重标度（见<a href="#共形图景">下文</a>）。</td></tr>
</table>

## 数值是如何得到的

* **Metropolis**（棋盘格扫描）是教科书式的单自旋更新。在 $T_c$ 处它存在临界慢化：自相关时间按 $\tau\sim L^{2.17}$ 个扫描增长。它*不会*在合理时间内使大格点达到平衡，而这一点本身就值得展示。
* **Wolff** 单簇翻转可以在几秒内使 $T_c$ 处的 $1024^2$ 格点达到平衡。若从*随机*构型出发，簇会长时间保持很小，因此 Wolff 的默认初始状态是有序态。Wolff 的蒙特卡洛时钟统计的是簇翻转次数。为了在不同温度之间比较，它还统计*等效扫描*数 = 被翻转的格点数 / $N$。
* **测量间隔是预先固定的。** 在与轨迹相关的时间点上对马尔可夫链采样会使样本产生偏差。这类时间点的一个例子是“在被翻转的格点数超过 $N$ 之后”。因此，采样阶段开始时，以 MC 单位计的间隔会被固定一次，此后绝不调整；`tests/test_worker.py` 和 `tests/test_sampling_bias.py` 对此加以防护。自适应、按时间预算的步进只用于平衡化阶段，以保持页面响应。
* **误差。** 实时视图中平均值的误差使用积分自相关时间（Sokal 的自洽窗口）。$G(r)$ 和拟合参数使用以约 $2\tau_{\rm int}$ 个样本为一块的 jackknife。预计算表格和批量脚本使用许多条独立链，其误差为链间的标准误。
* **连通关联。** 被减去的常数是系综平均值：在 $T_c$ 及其上方为 $\langle m\rangle^2$，在 $T_c$ 下方为 $\langle|m|\rangle^2$。后者是纯相约定：有限的周期系统会同时访问两个有序态。任何情况下都不会逐帧相减。拟合使用精确的渐近形式：
  - $T_c$ 之上为 $r^{-1/2}e^{-r/\xi}$（Ornstein–Zernike）；
  - $T_c$ 之下为 $r^{-2}e^{-r/\xi}$；
  - $T_c$ 处为 $r^{-\eta}$。
* **精确参照。** 页面与脚本会与以下精确结果比对：
  - Onsager 的 $e(T)$ 与 Yang 的自发磁化 $m(T)$；
  - 精确的关联长度：$T_c$ 之上 $\xi^{-1}=2(K^*-K)$，之下 $\xi^{-1}=4(K-K^*)$，其中 $\tanh K^*=e^{-2K}$；
  - Kaufman 给出的有限 $L\times L$ 环面的精确能量与自由能，这是周期性格点的正确参照；
  - 精确的临界两点函数：$\langle s_0s_r\rangle\to A\,r^{-1/4}$，其中 $A=2^{5/24}e^{1/4}\mathcal A^{-3}=0.70338\ldots$（$\mathcal A$ 为 Glaisher 常数），以及对角线上的 McCoy–Wu 乘积公式。

  以上这些都位于 `ising/exact.py` 中。
* **临界构型并不是“均衡”的。** 在 $T_c$ 处的 $L\times L$ 环面上，$m$ 的分布很宽且呈双峰，$\langle|m|\rangle\approx1.0\,L^{-1/8}$。在 $L=1024$ 时该值为 $0.42$，只有约 3 % 的样本满足 $|m|<0.1$。因此总有一种颜色占主导，最大的簇会贯穿整个系统：由于 $\Delta_\sigma=1/8$，序参量随 $L$ 衰减得非常缓慢。在盒子尺度上看起来均匀的图像具有*有限*的关联长度。它们来自从随机初态出发用局域更新所做的淬火，或来自 $T$ 略高于 $T_c$ 的情形，而不是临界平衡态。为了展示目的，`scripts/sample_configs.py --max-abs-m 0.05` 会抽取平衡样本，直到出现满足 $|m|\le0.05$ 的样本为止。这类样本带有后缀 `_balanced`，并在元数据中记录了这一筛选过程；它们是非典型的，但仍是系综的合法成员。
* 簇翻转动画展示的是采样过程，而不是材料随时间的演化。

## 共形图景

映射后图像的每个输出像素 $w$ 显示包含 $z=f^{-1}(w)$ 的格点的自旋。查找采用最近格点，不做插值；位于 $f(D)$ 之外的像素保持空白。当映射把格点元胞缩小到不足一个像素时，该像素取亚像素网格的面积平均，因此会变成灰色而不是出现混叠。当映射放大时，每个元胞都是一个实心方块。这些映射是解析的、在定义域上一一对应且没有临界点，因此保持角度，并具有光滑的局域放大率 $|f'(z)|$。

默认的一族映射是作用于正方形 $[-\tfrac12,\tfrac12]^2$ 的 Möbius 映射 $w=1/(z_0-z)$，其极点位于右边界之外半条边长处（$z_0=1$）。四条边都变成经过 $w=0$ 的圆弧：
- 右边界变为外侧的半圆；
- 左边界变为缺口；
- 上、下边界变为以 $\pm i$ 为圆心的单位圆。

$|f'|=1/|z_0-z|^2$ 在正方形内变化达 10 倍。因此缺口处显示的构型被缩小成细密纹理，而边缘处则被放大。

这幅图让临界连续极限的共形不变性显得*可信*，但它并不是统计检验。格点截断也会随其他一切一起被拉伸，而且周期样本是一个环面，而不是平面上的一个区域。要做定量检验，需要用两边边界条件匹配的独立模拟来比较 $\langle\sigma(z_1)\sigma(z_2)\rangle_D=|f'(z_1)|^{1/8}|f'(z_2)|^{1/8}\langle\sigma(f(z_1))\sigma(f(z_2))\rangle_{f(D)}$。这属于本实验室范围之外的内容。

## 无需浏览器的批量实验

所有计算都在 `ising` 包中；Web 服务器只是一个前端。脚本需要在项目目录下运行。温度以 $T_c$ 为单位给出。

```bash
python scripts/benchmark.py                                            # 本机上的内核吞吐量
python scripts/sample_configs.py --L 512 1024 --T 1.5 1.1 1.0 0.9      # 平衡样本 -> data/configs/
python scripts/sample_configs.py --L 1024 --T 1.0 --max-abs-m 0.05     # 满足 |m| <= 0.05 的临界样本 -> ..._balanced
python scripts/measure_correlation.py --L 512 --T 1.2 1.1 1.0          # 由 60 条并行链得到的 G(r) -> data/correlation/
python scripts/make_conformal_figures.py --L 1024                      # 共形图 -> figures/
python scripts/validate.py                                             # 物理检验 -> data/validation_report.md
bash scripts/run_batch_all.sh                                          # 重新生成所有随附数据集与图
```

`measure_correlation.py` 会在并行进程中运行独立的 Wolff 链，默认使用一半的逻辑 CPU。每条链从有序态出发平衡 200 个等效扫描，然后每 2 个等效扫描记录一个样本。`run_batch_all.sh` 在 64 核工作站上约需 20 分钟，在笔记本电脑上则需数小时。

开发机（AMD Threadripper）上的单线程速度约为：
- Metropolis：每秒 9000 万次格点更新；
- Wolff：每秒 3300 万次簇格点更新，即在 $T_c$ 处对 $1024^2$ 格点每次簇翻转约需 5 ms。

该包也可以直接使用：

```python
from ising.sampler import IsingSampler
from ising.exact import TC

s = IsingSampler(L=256, T=TC, algorithm="wolff", init="up", seed=1)
s.equilibrate(200)                   # 等效扫描数
k = s.units_per_sweep()              # 固定的采样间隔，在采样开始前确定
m = []
for _ in range(1000):
    s.update(k)
    m.append(abs(s.magnetization()))
```

`IsingSampler(L=256, M=2048)` 给出一个 $L\times M$ 的格点（行 $\times$ 列）。模块 `ising.measure` 对采样器做了封装，用于在选定位置测量关联函数：`critical_configs` 生成平衡构型，`pair_correlation` 与 `triple_correlation` 在这些构型上对 $s(z_1)s(z_2)$ 以及连通的 $s(0)s(z_2)e(z_3)$ 求平均并给出分块误差，`draw` 则绘制一个构型或它在映射 $w=f(z)$ 下的像。这些位置是用格点单位表示的复数，原点位于中间格点。

## 验证

`scripts/validate.py` 会写出 [`data/validation_report.md`](data/validation_report.md)。在 64 核上约需 2 分钟；`--quick` 会在几秒内给出一次快速验证。当前报告显示：

* **能量。** 在七个温度（$L=64$）下，$\langle e\rangle$ 与 Kaufman 的有限环面精确能量在约一个标准误内一致，精度为 $10^{-4}$–$10^{-3}$。在 $L=512$ 且温度为 $T_c$ 时，经过 20 个等效扫描的平衡化后，二者在 $0.5\sigma$ 内一致。
* **关联长度。** 当拟合窗口从 $2\xi$ 开始时，$G(r)$ 的 Ornstein–Zernike 拟合能把精确的 $\xi(T)$ 复现到约 1 %。
* **临界两点函数。** 在 $T_c$（$L=1024$）处，对角线上的 $G$ 与精确格点值在 $n=1$（$2/\pi$）处一致到 $0.07\,\%$，在 $n=2$（$16/3\pi^2$）处一致到 $0.15\,\%$。在 $n=1$ 且沿轴向时，它与 $1/\sqrt2$ 相符。在更远的距离上，它与平面值的比值按 $1+c\,r/L$ 增长，沿轴向与对角线都有相同的 $c\approx0.5$。这是来自 $\sigma\times\sigma$ 中能量算符（$\Delta_\varepsilon=1$）的环面修正。
* 内核也会在测试套件中与小型格点的精确枚举结果进行比较。

## 数据文件

* **构型。** `data/configs/<name>.npz` 以及 `.json` 保存 int8 自旋和元数据：模型、$L$、$T$、$T/T_c$、边界、随机种子、初始状态、算法、MC 时钟、平衡化、能量、磁化强度，以及生成脚本或*由实时模拟保存*。
  - 随附样本的命名为 `L<L>_T<t>Tc_seed<s>`（对按 $|m|$ 筛选的临界样本则带 `_balanced`）。
  - 从页面保存的文件以 `live_` 开头。
* **关联表。** `data/correlation/L<L>_T<t>Tc.npz` 以及 `.json` 保存 $r$、$G(r)$、每条链的 $G$、原始 $C(r)$、所有样本的磁化强度与能量，以及一份包含采样设置、精确参照和拟合的摘要。无论出现在哪里，页面都会把它们标记为*预计算*。
* **图片。** `figures/` 接收导出的 PNG，每张都附一份 JSON 记录，包含映射、样本元数据和渲染几何信息。该目录不纳入版本控制；参见 [`figures/README.md`](figures/README.md)。

在 Python 中可以用 `ising.io.load_config(path)` 加载构型，它返回 `(spins, metadata)`。

## 开发

```bash
pip install -e ".[dev]"                 # pytest、ruff、HTTP 测试客户端
python -m pytest                        # 完整测试套件（约 15 秒）
python -m pytest -m "not slow"          # 不启动服务器
ruff check .
```

测试套件涵盖以下内容：
- 内核与精确枚举结果的一致性；
- 精确公式；
- 不存在停止时间偏差；
- 关联估计量与拟合；
- 共形映射与渲染器；
- worker（固定的采样间隔、命令校验）；
- REST/WebSocket API，使用真实的 worker 进程；
- 浏览器映射代码与 Python 映射代码的一致性（需要 `node`）；
- 静态演示站点 `docs/`（`tests/test_static_site.py`，用普通 HTTP 服务驱动无头浏览器）。

一个浏览器冒烟测试会在无头 Chromium 中驱动全部五个场景，并在出现任何 JavaScript 错误时失败。要启用它，请运行 `pip install -e ".[ui]"`，然后运行 `python -m playwright install chromium`；静态演示页的测试同样需要这些依赖。

[`docs/architecture.md`](docs/architecture.md) 描述了进程、WebSocket 协议和 REST API。CI 工作流 `.github/workflows/ci.yml` 会在每次推送时运行 lint、测试、快速验证和浏览器测试。

```
ising/      计算部分，不含 Web 代码：内核、采样器、精确结果、关联、批量、
            粗粒化、共形映射与渲染、绘图、文件 I/O
server/     FastAPI 应用（REST + WebSocket）、实时链 worker 进程、单次翻转演示格点
web/        页面：index.html、app.js、每个场景一个 scene_*.js、conformal_maps.js、内置 plotly.js
scripts/    批量实验、图像导出、验证、基准测试、静态演示数据导出（make_static_data.py）
tests/      pytest 测试套件
data/       随附的构型与 G(r) 表格、验证报告
docs/       架构说明、README 图片、GitHub Pages 静态演示（index.html、static/、data/）
figures/    导出的图片（不纳入版本控制）
.github/    CI 工作流
```

静态演示页的文件均为纯静态资源，由 GitHub Pages 直接从 `docs/` 发布。`docs/static/` 中的
`i18n.js`、`conformal_maps.js` 和 `plotly-basic.min.js` 是 `web/` 中相应文件的副本；
修改 `data/` 中的构型或关联数据后，运行 `python scripts/make_static_data.py` 重新生成
`docs/data/*.json`。

## 参考文献

* L. Onsager, *Crystal statistics. I. A two-dimensional model with an order-disorder transition*, Phys. Rev. **65**, 117 (1944).
* B. Kaufman, *Crystal statistics. II. Partition function evaluated by spinor analysis*, Phys. Rev. **76**, 1232 (1949); see also P. D. Beale, Phys. Rev. Lett. **76**, 78 (1996).
* C. N. Yang, *The spontaneous magnetization of a two-dimensional Ising model*, Phys. Rev. **85**, 808 (1952).
* T. T. Wu, *Theory of Toeplitz determinants and the spin correlations of the two-dimensional Ising model. I*, Phys. Rev. **149**, 380 (1966).
* B. M. McCoy and T. T. Wu, *The Two-Dimensional Ising Model*, Harvard University Press (1973).
* T. T. Wu, B. M. McCoy, C. A. Tracy and E. Barouch, *Spin-spin correlation functions for the two-dimensional Ising model: exact theory in the scaling region*, Phys. Rev. B **13**, 316 (1976).
* N. Metropolis, A. W. Rosenbluth, M. N. Rosenbluth, A. H. Teller and E. Teller, *Equation of state calculations by fast computing machines*, J. Chem. Phys. **21**, 1087 (1953).
* U. Wolff, *Collective Monte Carlo updating for spin systems*, Phys. Rev. Lett. **62**, 361 (1989).
* A. D. Sokal, *Monte Carlo methods in statistical mechanics: foundations and new algorithms*, in *Functional Integration* (Cargèse 1996), Springer (1997).

## 许可与引用

MIT 许可证，见 [`LICENSE`](LICENSE)。内置的 plotly.js 同样采用 MIT 许可证（[`web/vendor/LICENSE-plotly.js.txt`](web/vendor/LICENSE-plotly.js.txt)）。如果你将本实验室用于教学材料或出版物，请按 [`CITATION.cff`](CITATION.cff) 中的说明进行引用。
