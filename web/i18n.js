// Tiny two-language layer for the lab page: English (default) and Simplified Chinese.
// Loaded before app.js and the scene scripts.  Static elements in index.html carry
// data-i18n / data-i18n-title attributes; dynamic strings in the scene scripts call
// I18N.t(key, vars).  The chosen language is remembered in localStorage; on a switch
// the page reloads so that every canvas, plot and label is rebuilt in the new language.
(function () {
  const en = {};
  const zh = {};

  // ------------------------------------------------------------ document / header
  Object.assign(en, {
    'doc.title': '2D Ising Monte Carlo Lab',
    'hdr.title': '2D Ising model — Monte Carlo laboratory',
    'hdr.subtitle': 'square lattice, nearest-neighbour ferromagnet, J = k<sub>B</sub> = 1, h = 0 &nbsp;·&nbsp; T<sub>c</sub> = 2/ln(1+√2) ≈ 2.2692 (infinite lattice)',
    'lang.title': 'Language / 语言',
    'st.connecting': 'connecting…',
    'st.connected': 'connected',
    'st.disconnected': 'disconnected – retrying',
    'st.sampling': 'sampling (statistics on)',
    'st.equilibrating': 'equilibrating',
    'st.periodic': 'periodic',
    'st.free': 'free',
    'st.paused': 'paused',
    'st.sweeps': '{n} sweeps',
    'st.clusterFlips': '{n} cluster flips (≈ {eq} sweeps)',
    'st.measuring': ' · measuring every {n} {unit}',
    'st.clusterFrac': ' · cluster {p}% of N',
    'st.acceptance': ' · acceptance {p}%',
    'st.loadedSource': 'loaded: {name}',
    'st.L': 'L = {L} ({bc}), seed {seed}',
    'unit.sweeps': 'sweeps',
    'unit.clusterFlips': 'cluster flips',
    'phase.sampling': 'sampling',
    'phase.equilibrating': 'equilibrating',
    'alg.wolff': 'Wolff',
    'alg.metropolis': 'Metropolis',
    'tab.lattice': '1 · Lattice &amp; single flips',
    'tab.phase': '2 · Temperature &amp; phase transition',
    'tab.corr': '3 · Correlation function',
    'tab.coarse': '4 · Scaling &amp; coarse-graining',
    'tab.conformal': '5 · Conformal map',
  });
  Object.assign(zh, {
    'doc.title': '二维 Ising 蒙特卡洛实验室',
    'hdr.title': '二维 Ising 模型 — 蒙特卡洛实验室',
    'hdr.subtitle': '方格晶格，最近邻铁磁体，J = k<sub>B</sub> = 1，h = 0 &nbsp;·&nbsp; T<sub>c</sub> = 2/ln(1+√2) ≈ 2.2692（无限晶格）',
    'lang.title': '语言 / Language',
    'st.connecting': '连接中…',
    'st.connected': '已连接',
    'st.disconnected': '连接断开，正在重试',
    'st.sampling': '采样中（统计已开启）',
    'st.equilibrating': '平衡中',
    'st.periodic': '周期',
    'st.free': '自由',
    'st.paused': '已暂停',
    'st.sweeps': '{n} 次扫描',
    'st.clusterFlips': '{n} 次团簇翻转（≈ {eq} 次扫描）',
    'st.measuring': ' · 每 {n} {unit}测量一次',
    'st.clusterFrac': ' · 团簇占 N 的 {p}%',
    'st.acceptance': ' · 接受率 {p}%',
    'st.loadedSource': '已加载：{name}',
    'st.L': 'L = {L}（{bc}），种子 {seed}',
    'unit.sweeps': '次扫描',
    'unit.clusterFlips': '次团簇翻转',
    'phase.sampling': '采样中',
    'phase.equilibrating': '平衡中',
    'alg.wolff': 'Wolff',
    'alg.metropolis': 'Metropolis',
    'tab.lattice': '1 · 晶格与单次翻转',
    'tab.phase': '2 · 温度与相变',
    'tab.corr': '3 · 关联函数',
    'tab.coarse': '4 · 标度与粗粒化',
    'tab.conformal': '5 · 共形映射',
  });

  // -------------------------------------------------------------- shared controls
  Object.assign(en, {
    'sim.title': 'Simulation',
    'sim.temperature': 'Temperature',
    'sim.tempTitle': 'T in units of J/k_B',
    'sim.latticeL': 'Lattice L',
    'sim.seed': 'Seed',
    'sim.initial': 'Initial state',
    'sim.init.up': 'ordered (all up)',
    'sim.init.random': 'random (T = ∞)',
    'sim.init.down': 'ordered (all down)',
    'sim.algorithm': 'Algorithm',
    'sim.alg.wolff': 'Wolff clusters',
    'sim.alg.metropolis': 'Metropolis sweeps',
    'sim.boundary': 'Boundary',
    'sim.bc.periodic': 'periodic',
    'sim.bc.free': 'free',
    'sim.speed': 'Speed',
    'sim.speed.slow': 'slow',
    'sim.speed.medium': 'medium',
    'sim.speed.full': 'full',
    'sim.apply': 'Apply / new run',
    'sim.applyTitle': 'new configuration with the parameters above',
    'sim.start': 'Start',
    'sim.pause': 'Pause',
    'sim.step': 'Step',
    'sim.stepTitle': 'one MC unit: one sweep (Metropolis) or one cluster flip (Wolff)',
    'sim.startSampling': 'Start sampling',
    'sim.startSamplingTitle': 'declare the chain equilibrated: statistics start from zero now',
    'sim.requilibrate': 'Re-equilibrate',
    'sim.requilibrateTitle': 'back to the equilibration phase (statistics are cleared)',
    'sim.highlight': 'highlight the last Wolff cluster',
    'sim.save': 'Save configuration',
    'sim.loadSaved': 'load saved…',
    'sim.note': 'MC updates label the <em>sampling process</em> (sweeps or cluster flips), not physical time. Changing T, L, seed or the initial state restarts equilibration and clears the statistics; switching the algorithm keeps the configuration and restarts the statistics.',
    'app.saveHint': 'saved data/configs/{name}.npz',
    'app.loadHint': 'loaded {name} (paused; press Start)',
    'app.workerError': 'worker: {text}',
  });
  Object.assign(zh, {
    'sim.title': '模拟设置',
    'sim.temperature': '温度',
    'sim.tempTitle': 'T 的单位为 J/k_B',
    'sim.latticeL': '晶格尺寸 L',
    'sim.seed': '随机种子',
    'sim.initial': '初始状态',
    'sim.init.up': '有序（全向上）',
    'sim.init.random': '随机（T = ∞）',
    'sim.init.down': '有序（全向下）',
    'sim.algorithm': '算法',
    'sim.alg.wolff': 'Wolff 团簇更新',
    'sim.alg.metropolis': 'Metropolis 扫描',
    'sim.boundary': '边界条件',
    'sim.bc.periodic': '周期',
    'sim.bc.free': '自由',
    'sim.speed': '速度',
    'sim.speed.slow': '慢',
    'sim.speed.medium': '中',
    'sim.speed.full': '全速',
    'sim.apply': '应用 / 新建运行',
    'sim.applyTitle': '用上面的参数新建构型',
    'sim.start': '开始',
    'sim.pause': '暂停',
    'sim.step': '单步',
    'sim.stepTitle': '一个 MC 单位：Metropolis 为一次扫描，Wolff 为一次团簇翻转',
    'sim.startSampling': '开始采样',
    'sim.startSamplingTitle': '声明链已达到平衡：统计从现在开始重新计数',
    'sim.requilibrate': '重新平衡',
    'sim.requilibrateTitle': '返回平衡阶段（统计将被清零）',
    'sim.highlight': '高亮最后一次 Wolff 团簇',
    'sim.save': '保存构型',
    'sim.loadSaved': '加载已保存…',
    'sim.note': 'MC 更新的计数单位是<em>采样过程</em>（扫描次数或团簇翻转次数），而不是物理时间。改变 T、L、随机种子或初始状态会重新开始平衡并清零统计；切换算法会保留当前构型，但重新开始统计。',
    'app.saveHint': '已保存 data/configs/{name}.npz',
    'app.loadHint': '已加载 {name}（已暂停，按“开始”）',
    'app.workerError': '工作进程：{text}',
  });

  // ---------------------------------------------------------- scene 1 (small lattice)
  Object.assign(en, {
    's1.title': 'Small lattice',
    's1.initial': 'Initial',
    's1.init.random': 'random',
    's1.init.up': 'all up',
    's1.new': 'New lattice',
    's1.step': 'One Metropolis step',
    's1.run10': '10 steps',
    's1.run100': '100 steps',
    's1.sweep': '1 sweep (L² steps)',
    's1.sweep100': '100 sweeps',
    's1.note': 'Click a site to attempt a flip <em>there</em>; the buttons pick random sites. A Metropolis step: choose a site, compute ΔE = 2 s<sub>i</sub> h<sub>i</sub> with h<sub>i</sub> the sum of the four neighbours, accept with probability min(1, e<sup>−ΔE/T</sup>).',
    's1.lastUpdate': 'Last update',
    's1.noUpdate': 'no update yet',
    's1.lattice': 'Lattice',
    's1.note2': 'Configuration probability P[s] ∝ exp(−H/T) with H = −Σ<sub>⟨ij⟩</sub> s<sub>i</sub>s<sub>j</sub>. Detailed balance with these acceptance rates makes the Markov chain sample exactly this Boltzmann weight; the chain visits configurations, it does not follow the material\'s real-time dynamics.',
    's1.stats.L': 'L = {L} ({bc}), N = {N} spins',
    's1.stats.attempts': 'attempts {a}, accepted {acc}',
    's1.noDetail': 'no single-step details (run buttons use the compiled kernel)',
    's1.pAlways': '1 (ΔE ≤ 0: always accepted)',
    's1.detail': 'site (row {i}, col {j}):  s = {s}\nneighbour sum h = {h}   ({k} neighbours, blue)\nΔE = 2 s h = {dE}\nacceptance p = min(1, e^(−ΔE/T)) = {p}',
    's1.randomU': 'random u = {u}  →  {outcome}',
    's1.flip': 'u < p: FLIP (green)',
    's1.keep': 'u ≥ p: keep (red)',
    's1.alwaysFlip': '→ FLIP (green)',
    'sub.none': 'none',
  });
  Object.assign(zh, {
    's1.title': '小晶格',
    's1.initial': '初始状态',
    's1.init.random': '随机',
    's1.init.up': '全向上',
    's1.new': '新建晶格',
    's1.step': '单次 Metropolis 更新',
    's1.run10': '10 步',
    's1.run100': '100 步',
    's1.sweep': '1 次扫描（L² 步）',
    's1.sweep100': '100 次扫描',
    's1.note': '点击任意格点，尝试<em>在该处</em>翻转；按钮会随机选取格点。一次 Metropolis 更新：选取格点，计算 ΔE = 2 s<sub>i</sub> h<sub>i</sub>（h<sub>i</sub> 为四个近邻自旋之和），以概率 min(1, e<sup>−ΔE/T</sup>) 接受。',
    's1.lastUpdate': '最近一次更新',
    's1.noUpdate': '尚未更新',
    's1.lattice': '晶格',
    's1.note2': '构型概率 P[s] ∝ exp(−H/T)，其中 H = −Σ<sub>⟨ij⟩</sub> s<sub>i</sub>s<sub>j</sub>。这些接受率满足细致平衡，因此马尔可夫链精确地抽样这一玻尔兹曼权重；链只是在遍历构型，并不对应材料的真实时间动力学。',
    's1.stats.L': 'L = {L}（{bc}），N = {N} 个自旋',
    's1.stats.attempts': '尝试 {a} 次，接受 {acc} 次',
    's1.noDetail': '无单步细节（运行按钮使用编译后的内核）',
    's1.pAlways': '1（ΔE ≤ 0：总是接受）',
    's1.detail': '格点（第 {i} 行，第 {j} 列）：  s = {s}\n近邻和 h = {h}   （{k} 个近邻，蓝色）\nΔE = 2 s h = {dE}\n接受概率 p = min(1, e^(−ΔE/T)) = {p}',
    's1.randomU': '随机数 u = {u}  →  {outcome}',
    's1.flip': 'u < p：翻转（绿色）',
    's1.keep': 'u ≥ p：保持（红色）',
    's1.alwaysFlip': '→ 翻转（绿色）',
    'sub.none': '无',
  });

  // ------------------------------------------------------- scene 2 (phase transition)
  Object.assign(en, {
    's2.snapshots': 'Snapshots — compare configurations side by side',
    's2.highT': 'high T',
    's2.nearTc': 'near T<sub>c</sub>',
    's2.lowT': 'low T',
    's2.capture': 'capture current',
    's2.note': 'Sampling statistics (right) accumulate only after <em>Start sampling</em>: ⟨e⟩, ⟨|m|⟩ with autocorrelation-corrected errors, and the distribution of m. The Onsager curves are for the infinite lattice; on a finite L×L torus the transition is smoothed and |m| stays finite above T<sub>c</sub>.',
    's2.cap': 'L = {L} · T = {T} ({Tc} Tc) · {phase} · MC time {mc}{cluster} · white = spin up, black = spin down',
    's2.cluster': ' · orange = last flipped cluster',
    's2.seriesTitle': 'm and e per site vs MC {unit} ({phase})',
    's2.histTitle': 'distribution of m over {n} samples<br>⟨|m|⟩ = {mabs} ± {mabsErr} · ⟨e⟩ = {e} ± {eErr}',
    's2.histEmpty': 'distribution of m<br>press "Start sampling" to accumulate',
    's2.mOnsager': 'm(T) Onsager, L = ∞',
    's2.eOnsager': 'e(T) Onsager, L = ∞',
    's2.mNow': '|m| now',
    's2.eNow': 'e now',
    's2.mMean': '⟨|m|⟩ (L={L})',
    's2.eMean': '⟨e⟩ (L={L})',
    's2.onsagerTitle': 'exact infinite-lattice curves vs this finite run',
    's2.snapCap': 'T = {T} = {Tc} Tc, L = {L}, {phase}',
  });
  Object.assign(zh, {
    's2.snapshots': '快照 — 并排比较构型',
    's2.highT': '高温',
    's2.nearTc': 'T<sub>c</sub> 附近',
    's2.lowT': '低温',
    's2.capture': '捕获当前',
    's2.note': '采样统计（右侧）只在点击<em>开始采样</em>后开始累计：⟨e⟩、⟨|m|⟩（误差已做自相关修正）以及 m 的分布。Onsager 曲线对应无限晶格；在有限 L×L 环面上相变被抹平，T<sub>c</sub> 以上 |m| 仍为有限值。',
    's2.cap': 'L = {L} · T = {T}（{Tc} Tc） · {phase} · MC 时间 {mc}{cluster} · 白色 = 自旋向上，黑色 = 自旋向下',
    's2.cluster': ' · 橙色 = 最后一次翻转的团簇',
    's2.seriesTitle': '每格点 m 与 e 随 MC 的演化（{unit}；{phase}）',
    's2.histTitle': 'm 的分布（{n} 个样本）<br>⟨|m|⟩ = {mabs} ± {mabsErr} · ⟨e⟩ = {e} ± {eErr}',
    's2.histEmpty': 'm 的分布<br>点击“开始采样”开始累计',
    's2.mOnsager': 'm(T) Onsager，L = ∞',
    's2.eOnsager': 'e(T) Onsager，L = ∞',
    's2.mNow': '当前 |m|',
    's2.eNow': '当前 e',
    's2.mMean': '⟨|m|⟩ (L={L})',
    's2.eMean': '⟨e⟩ (L={L})',
    's2.onsagerTitle': '无限晶格精确曲线 vs 本次有限尺寸模拟',
    's2.snapCap': 'T = {T} = {Tc} Tc，L = {L}，{phase}',
  });

  // ----------------------------------------------------- scene 3 (correlation function)
  Object.assign(en, {
    's3.axes': 'Axes',
    's3.axes.linlin': 'linear',
    's3.axes.semilog': 'semi-log (ln G vs r)',
    's3.axes.loglog': 'log-log',
    's3.connected': 'Connected part',
    's3.sub.auto': 'auto (⟨m⟩² at/above T<sub>c</sub>, ⟨|m|⟩² below)',
    's3.sub.abs': 'C(r) − ⟨|m|⟩² (pure phase, T &lt; T<sub>c</sub>)',
    's3.sub.none': 'raw C(r)',
    's3.fit': 'Fit',
    's3.fit.auto': 'auto (power at T<sub>c</sub>, else exp.)',
    's3.fit.exp': 'exponential',
    's3.fit.power': 'power law',
    's3.rmin': 'fit r<sub>min</sub>',
    's3.rminPh': 'auto: 2, or ξ',
    's3.rmax': 'fit r<sub>max</sub>',
    's3.rmaxPh': 'auto: L/4, or 6ξ',
    's3.oz': 'asymptotic prefactor (r<sup>−1/2</sup> above T<sub>c</sub>, r<sup>−2</sup> below)',
    's3.refPower': 'show r<sup>−1/4</sup> reference',
    's3.refExp': 'show exp(−r/ξ<sub>exact</sub>) reference',
    's3.accumulate': 'accumulate G(r) while sampling',
    's3.clear': 'Clear live statistics',
    's3.overlay': 'overlay precomputed dataset…',
    's3.removeOverlay': 'remove overlay',
    's3.note': 'G(r) = ⟨s(x)s(x+r)⟩ − ⟨s⟩² along the lattice axes (both directions averaged), from raw equilibrium samples. Errors: consecutive samples are grouped in blocks of ≈2τ<sub>int</sub> and a jackknife over blocks is used for G and for the fitted parameters. Reference lines are theory for the infinite lattice: at T<sub>c</sub>, G ~ r<sup>−1/4</sup> (Δ<sub>σ</sub> = 1/8) for a ≪ r ≪ L; above T<sub>c</sub> the exact Onsager ξ(T). Periodic images bend the curve up near r ≈ L/2; do not fit there.',
    's3.liveName': 'live: L = {L}, T = {T} Tc, {n} samples',
    's3.preName': 'precomputed: L = {L}, T = {T} Tc, {n} samples',
    's3.fitName': 'fit {formula} on [{rmin}, {rmax}] ({which})',
    's3.kind.live': 'live',
    's3.kind.pre': 'precomputed',
    's3.refPowerName': 'reference r^(−1/4) (critical, L = ∞), normalised at r_min',
    's3.refExpName': 'reference r^(−{p}) exp(−r/ξ), exact ξ(T) = {xi} (L = ∞{phase}), normalised at r_min',
    's3.ordered': ', ordered phase',
    's3.r.liveHeader': 'LIVE  ({alg}, {bc}, seed {seed})',
    's3.r.samples': 'samples {n}, block size {b} (τ_int[m²] ≈ {tau}), {nb} blocks → jackknife errors',
    's3.r.subtract': 'subtracted constant {c} = {val}   (⟨m⟩ = {m}, ⟨|m|⟩ = {mabs})',
    's3.r.powerFit': 'power-law fit r ∈ [{rmin}, {rmax}]: η = {eta} ± {err}   (theory 1/4 = 2Δσ)',
    's3.r.expFit': 'exponential fit r ∈ [{rmin}, {rmax}]{prefactor}: ξ = {xi} ± {err}   (exact L = ∞: {exact})',
    's3.r.prefactor': ' with r^(−{p})',
    's3.r.ordered': ' [ordered phase; asymptotic form r^(−2) e^(−r/ξ)]',
    's3.r.noFit': 'fit: not enough points',
    's3.r.metroNote': 'note: with Metropolis near Tc the true autocorrelation time is ~L^2.2 sweeps (≈ {x} here); a short run underestimates τ_int and the errors — use Wolff for statistics\n',
    's3.r.noSamples': 'LIVE: no samples yet — press "Start sampling" in the Simulation panel (G(r) accumulates only in the sampling phase).\n',
    's3.r.preHeader': 'PRECOMPUTED {name}  ({nc} independent chains × {ns} samples, errors over chains, generated by {src})',
    's3.r.preEnergy': '⟨e⟩ = {e} ± {err} (exact L=∞: {exact}); subtract {sub}',
    's3.plotTitle': 'connected two-point function G(r) along lattice axes',
    's3.xTitle': 'r (lattice spacings)',
  });
  Object.assign(zh, {
    's3.axes': '坐标轴',
    's3.axes.linlin': '线性',
    's3.axes.semilog': '半对数（ln G 对 r）',
    's3.axes.loglog': '双对数',
    's3.connected': '连通部分',
    's3.sub.auto': '自动（T ≥ T<sub>c</sub> 用 ⟨m⟩²，T &lt; T<sub>c</sub> 用 ⟨|m|⟩²）',
    's3.sub.abs': 'C(r) − ⟨|m|⟩²（纯相，T &lt; T<sub>c</sub>）',
    's3.sub.none': '原始 C(r)',
    's3.fit': '拟合',
    's3.fit.auto': '自动（T<sub>c</sub> 用幂律，其余用指数）',
    's3.fit.exp': '指数',
    's3.fit.power': '幂律',
    's3.rmin': '拟合 r<sub>min</sub>',
    's3.rminPh': '自动：2，或 ξ',
    's3.rmax': '拟合 r<sub>max</sub>',
    's3.rmaxPh': '自动：L/4，或 6ξ',
    's3.oz': '渐近前因子（T<sub>c</sub> 以上 r<sup>−1/2</sup>，以下 r<sup>−2</sup>）',
    's3.refPower': '显示 r<sup>−1/4</sup> 参考线',
    's3.refExp': '显示 exp(−r/ξ<sub>exact</sub>) 参考线',
    's3.accumulate': '采样时累计 G(r)',
    's3.clear': '清除实时统计',
    's3.overlay': '叠加预计算数据集…',
    's3.removeOverlay': '移除叠加',
    's3.note': 'G(r) = ⟨s(x)s(x+r)⟩ − ⟨s⟩² 沿晶格轴计算（两个方向取平均），来自原始平衡样本。误差：将连续样本按约 2τ<sub>int</sub> 分块，对 G 和拟合参数使用块 jackknife。参考线是无限晶格的理论结果：在 T<sub>c</sub>，当 a ≪ r ≪ L 时 G ~ r<sup>−1/4</sup>（Δ<sub>σ</sub> = 1/8）；T<sub>c</sub> 以上为精确的 Onsager ξ(T)。周期镜像会在 r ≈ L/2 附近把曲线上翘，不要在那里拟合。',
    's3.liveName': '实时：L = {L}，T = {T} Tc，{n} 个样本',
    's3.preName': '预计算：L = {L}，T = {T} Tc，{n} 个样本',
    's3.fitName': '拟合 {formula}，区间 [{rmin}, {rmax}]（{which}）',
    's3.kind.live': '实时',
    's3.kind.pre': '预计算',
    's3.refPowerName': '参考 r^(−1/4)（临界，L = ∞），在 r_min 处归一化',
    's3.refExpName': '参考 r^(−{p}) exp(−r/ξ)，精确 ξ(T) = {xi}（L = ∞{phase}），在 r_min 处归一化',
    's3.ordered': '，有序相',
    's3.r.liveHeader': '实时  （{alg}，{bc}，种子 {seed}）',
    's3.r.samples': '样本数 {n}，块大小 {b}（τ_int[m²] ≈ {tau}），{nb} 个块 → jackknife 误差',
    's3.r.subtract': '扣除常数 {c} = {val}   （⟨m⟩ = {m}，⟨|m|⟩ = {mabs}）',
    's3.r.powerFit': '幂律拟合 r ∈ [{rmin}, {rmax}]：η = {eta} ± {err}   （理论值 1/4 = 2Δσ）',
    's3.r.expFit': '指数拟合 r ∈ [{rmin}, {rmax}]{prefactor}：ξ = {xi} ± {err}   （L = ∞ 精确值：{exact}）',
    's3.r.prefactor': '（含 r^(−{p}) 因子）',
    's3.r.ordered': ' [有序相；渐近形式 r^(−2) e^(−r/ξ)]',
    's3.r.noFit': '拟合：数据点不足',
    's3.r.metroNote': '注意：在 T_c 附近使用 Metropolis 时，真实自相关时间约为 L^2.2 次扫描（此处约 {x}）；短时间运行会低估 τ_int 与误差 —— 统计请使用 Wolff 算法\n',
    's3.r.noSamples': '实时：尚无样本 —— 请在“模拟设置”面板中点击“开始采样”（G(r) 只在采样阶段累计）。\n',
    's3.r.preHeader': '预计算 {name}  （{nc} 条独立链 × {ns} 个样本，误差来自各链，由 {src} 生成）',
    's3.r.preEnergy': '⟨e⟩ = {e} ± {err}（L=∞ 精确值：{exact}）；扣除 {sub}',
    's3.plotTitle': '沿晶格轴的连通两点函数 G(r)',
    's3.xTitle': 'r（晶格间距）',
  });

  // ------------------------------------------------ scene 4 (coarse graining)
  Object.assign(en, {
    's4.source': 'Source',
    's4.current': 'current configuration',
    's4.block': 'block b',
    's4.levels': 'levels',
    's4.run': 'Coarse-grain',
    's4.crop': 'zoom crop: side',
    's4.auto': 'refresh every 2 s while the live chain runs',
    's4.note': '<b>Zoom</b> cuts a sub-square and magnifies it to the size of the full lattice: at T<sub>c</sub> the crop looks statistically like the whole (scale invariance); away from T<sub>c</sub> the zoom exposes the finite correlation length. <b>Block spins</b> use the majority rule on b×b blocks (odd b: no ties). Repeating it moves an off-critical system towards a trivial fixed point (T &gt; T<sub>c</sub>: random; T &lt; T<sub>c</sub>: uniform) while the critical system keeps its look — the intuition behind the renormalization group. This is an illustration of coarse graining, not a computed RG flow.',
    's4.origin.live': 'live simulation',
    's4.origin.saved': 'saved configuration {name}',
    's4.rule.ties': 'majority rule (ties broken randomly)',
    's4.rule.odd': 'majority rule (odd block, no ties)',
    's4.status.saved': 'saved from the live simulation (phase: {phase})',
    's4.info': '{origin} — L = {L}, T = {T} = {Tc} Tc, {alg}, {phase}\nrule: {rule}, b = {b}',
    's4.original': 'original',
    's4.zoom': 'zoom',
    's4.zoomCap': 'central {size}×{size} sub-square magnified ×{frac}',
    's4.blockTitle': 'block spins ×{k}',
    's4.blockCap': 'b = {b} majority rule applied {k}×: {L}×{L} block spins, each shown at {scale}× size',
  });
  Object.assign(zh, {
    's4.source': '数据来源',
    's4.current': '当前构型',
    's4.block': '块大小 b',
    's4.levels': '层数',
    's4.run': '粗粒化',
    's4.crop': '放大裁剪边长',
    's4.auto': '实时链运行时每 2 秒刷新',
    's4.note': '<b>放大</b>会裁出一个子方块并放大到整个晶格的大小：在 T<sub>c</sub>，裁剪块在统计上看起来与整体一样（标度不变性）；偏离 T<sub>c</sub> 时，放大暴露了有限的关联长度。<b>块自旋</b>在 b×b 块上使用多数表决（奇数 b 无平局）。重复该操作会把偏离临界的系统推向平庸不动点（T &gt; T<sub>c</sub>：随机；T &lt; T<sub>c</sub>：均匀），而临界系统保持原有面貌 —— 这正是重整化群背后的直觉。这只是粗粒化的示意，而不是计算出的 RG 流。',
    's4.origin.live': '实时模拟',
    's4.origin.saved': '已保存构型 {name}',
    's4.rule.ties': '多数表决（平票时随机决定）',
    's4.rule.odd': '多数表决（奇数块，无平局）',
    's4.status.saved': '从实时模拟保存（阶段：{phase}）',
    's4.info': '{origin} — L = {L}，T = {T} = {Tc} Tc，{alg}，{phase}\n规则：{rule}，b = {b}',
    's4.original': '原始',
    's4.zoom': '放大',
    's4.zoomCap': '中心 {size}×{size} 子方块放大 ×{frac}',
    's4.blockTitle': '块自旋 ×{k}',
    's4.blockCap': 'b = {b} 多数表决应用 {k} 次：{L}×{L} 个块自旋，每个显示为 {scale}× 大小',
  });

  // ---------------------------------------------------- scene 5 (conformal map)
  Object.assign(en, {
    's5.map': 'Map',
    's5.source': 'Source',
    's5.current': 'current configuration (live)',
    's5.currentShort': 'current',
    's5.family': 'Family',
    's5.fam.inversion': 'w = 1/(z₀ − z) on [−½, ½]², pole z₀ = ½ + d (the classic notched half-disc)',
    's5.fam.power': 'w = z^p on the square [a, a+1]×[−½, ½]',
    's5.fam.exp': 'w = exp(s z) on [0,1]×[−½, ½]',
    's5.fam.mobius': 'disc automorphism (z−c)/(1−c̄z)',
    's5.display': 'Display',
    's5.gridPrefix': 'overlay lattice grid, every',
    's5.gridSuffix': 'sites',
    's5.mag': 'shade by local magnification |f′|',
    's5.ss': 'preview anti-aliasing',
    's5.ss.off': 'off (nearest site)',
    's5.ss.2': '2×2 sub-pixels',
    's5.ss.3': '3×3 sub-pixels',
    's5.export': 'Export (server-side, full resolution)',
    's5.exportPair': 'Export this pair',
    's5.ppc': 'pixels / least-magnified cell',
    's5.compare': '2×2 comparison:',
    's5.exportCompare': 'Export comparison',
    's5.origCap': 'original square,',
    's5.note': 'The right picture is the same configuration pulled back through f: every output pixel w shows the spin at z = f<sup>−1</sup>(w) (nearest site, no interpolation; blank outside f(D)). f is analytic and one-to-one on D with f′ ≠ 0, so angles are preserved and the local magnification |f′(z)| varies smoothly with position. Off criticality the finite correlation length is stretched by a position-dependent factor; at T<sub>c</sub> structure exists on all scales, so the local rescaling has nothing to single out — the picture motivates the conjecture that the critical continuum limit is conformally invariant. It is a visual statement, not a statistical test: the lattice cut-off is stretched too, and a periodic sample is a torus, not a plane region.',
    's5.ctrl.d': 'pole distance d from the right edge (z₀ = ½ + d)',
    's5.ctrl.a': 'offset a (distance of the square from the origin)',
    's5.ctrl.p': 'exponent p',
    's5.ctrl.s': 'scale s (radial range e^s)',
    's5.ctrl.c_re': 'Re c',
    's5.ctrl.c_im': 'Im c',
    's5.invalid': 'invalid parameters: the map must be one-to-one on the domain (inversion: d > 0; power: p·atan(1/2a) < π; exp: s < 2π; Möbius: |c| < 1)',
    's5.mappedCap': '{formula} — image of the {domain}',
    's5.domain.square': 'square [{x0}, {x1}] × [{y0}, {y1}]',
    's5.domain.disc': 'disc |z| ≤ ½ inscribed in the square',
    's5.readout': '{formula}\ndomain D: {domain}\n|f′| ranges from {min} to {max} over D (ratio {ratio})\nscreen: one lattice cell covers {lo} – {hi} px{avg}\nrender {ms} ms',
    's5.avg': ' (cells below 1 px are area-averaged over {n}×{n} sub-pixels, hence the grey)',
    's5.undersample': ' (< 1 px: the preview undersamples)',
    's5.label.live': 'live, L = {L}, T = {T} = {Tc} Tc, {phase}',
    's5.label.saved': '{name}: L = {L}, T = {T} = {Tc} Tc (saved)',
    's5.rendering': 'rendering on the server…',
    's5.exported': 'exported {label}: mapped image {w}×{h} px',
    's5.exportedCompare': 'exported comparison {label}',
  });
  Object.assign(zh, {
    's5.map': '映射',
    's5.source': '数据来源',
    's5.current': '当前构型（实时）',
    's5.currentShort': '当前',
    's5.family': '映射族',
    's5.fam.inversion': 'w = 1/(z₀ − z)，定义域 [−½, ½]²，极点 z₀ = ½ + d（经典带缺口半圆盘）',
    's5.fam.power': 'w = z^p，定义域为正方形 [a, a+1]×[−½, ½]',
    's5.fam.exp': 'w = exp(s z)，定义域为 [0,1]×[−½, ½]',
    's5.fam.mobius': '圆盘自同构 (z−c)/(1−c̄z)',
    's5.display': '显示',
    's5.gridPrefix': '叠加晶格网格，每',
    's5.gridSuffix': '个格点',
    's5.mag': '按局域放大率 |f′| 着色',
    's5.ss': '预览抗锯齿',
    's5.ss.off': '关闭（最近格点）',
    's5.ss.2': '2×2 子像素',
    's5.ss.3': '3×3 子像素',
    's5.export': '导出（服务器端，全分辨率）',
    's5.exportPair': '导出这一对图像',
    's5.ppc': '每个最小放大格点的像素数',
    's5.compare': '2×2 对比：',
    's5.exportCompare': '导出对比图',
    's5.origCap': '原始正方形，',
    's5.note': '右图是通过 f 拉回的同一构型：每个输出像素 w 显示 z = f<sup>−1</sup>(w) 处的自旋（取最近格点，不做插值；f(D) 之外留空）。f 在 D 上解析且一一对应、f′ ≠ 0，因此保持角度，局域放大率 |f′(z)| 随位置光滑变化。偏离临界时，有限的关联长度会被与位置有关的因子拉伸；在 T<sub>c</sub>，各尺度上都有结构，局域重标度无从突出任何特定尺度 —— 这张图暗示了临界连续极限具有共形不变性的猜想。它只是直观展示，不是统计检验：晶格截断同样被拉伸，而且周期样本是环面而非平面区域。',
    's5.ctrl.d': '极点距右边缘的距离 d（z₀ = ½ + d）',
    's5.ctrl.a': '偏移 a（正方形到原点的距离）',
    's5.ctrl.p': '指数 p',
    's5.ctrl.s': '尺度 s（径向范围 e^s）',
    's5.ctrl.c_re': 'Re c',
    's5.ctrl.c_im': 'Im c',
    's5.invalid': '参数无效：映射必须在定义域上一一对应（反演：d > 0；幂映射：p·atan(1/2a) < π；指数映射：s < 2π；Möbius：|c| < 1）',
    's5.mappedCap': '{formula} — {domain} 的像',
    's5.domain.square': '正方形 [{x0}, {x1}] × [{y0}, {y1}]',
    's5.domain.disc': '内接于正方形的圆盘 |z| ≤ ½',
    's5.readout': '{formula}\n定义域 D：{domain}\n在 D 上 |f′| 的范围为 {min} 到 {max}（比值 {ratio}）\n屏幕：一个晶格单元覆盖 {lo} – {hi} px{avg}\n渲染 {ms} ms',
    's5.avg': '（小于 1 px 的单元按 {n}×{n} 子像素做面积平均，因此呈灰色）',
    's5.undersample': '（< 1 px：预览采样不足）',
    's5.label.live': '实时，L = {L}，T = {T} = {Tc} Tc，{phase}',
    's5.label.saved': '{name}：L = {L}，T = {T} = {Tc} Tc（已保存）',
    's5.rendering': '服务器正在渲染…',
    's5.exported': '已导出 {label}：映射图 {w}×{h} px',
    's5.exportedCompare': '已导出对比图 {label}',
  });

  // @@CHUNKS@@

  // ------------------------------------------------------------------- machinery
  const state = { lang: 'en' };
  const listeners = [];

  function lookup(key) {
    const cur = dict()[key];
    if (cur !== undefined) return cur;
    if (en[key] !== undefined) return en[key];
    return key;
  }
  function dict() { return state.lang === 'zh' ? zh : en; }

  function t(key, vars) {
    let s = lookup(key);
    if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m));
    return s;
  }

  const I18N = {
    get lang() { return state.lang; },
    t,
    // extra strings for other pages that reuse this layer (e.g. the static demo site)
    merge(add) {
      if (add.en) Object.assign(en, add.en);
      if (add.zh) Object.assign(zh, add.zh);
    },
    // display helpers for values that the server sends as English identifiers
    phase(p) { return p === 'sampling' ? t('phase.sampling') : p === 'equilibrating' ? t('phase.equilibrating') : p; },
    algorithm(a) { return a === 'wolff' ? t('alg.wolff') : a === 'metropolis' ? t('alg.metropolis') : (a || ''); },
    unit(u) { return u === 'sweeps' ? t('unit.sweeps') : u === 'cluster flips' ? t('unit.clusterFlips') : (u || ''); },
    subtract(v) { return v === 'none' ? t('sub.none') : v === 'mean' ? '⟨m⟩²' : v === 'abs' ? '⟨|m|⟩²' : (v || ''); },
    apply(root) {
      const scope = root || document;
      scope.querySelectorAll('[data-i18n]').forEach(el => { el.innerHTML = t(el.dataset.i18n); });
      scope.querySelectorAll('[data-i18n-title]').forEach(el => { el.title = t(el.dataset.i18nTitle); });
      scope.querySelectorAll('[data-i18n-placeholder]').forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
      document.documentElement.lang = state.lang === 'zh' ? 'zh-CN' : 'en';
      document.title = t('doc.title');
    },
    setLang(lang) {
      state.lang = lang === 'zh' ? 'zh' : 'en';
      try { localStorage.setItem('ising.lang', state.lang); } catch (e) { /* private mode */ }
      I18N.apply();
      listeners.forEach(fn => { try { fn(state.lang); } catch (e) { console.error(e); } });
    },
    onChange(fn) { listeners.push(fn); },
    ready: false,
  };

  try {
    const saved = localStorage.getItem('ising.lang');
    if (saved === 'zh' || saved === 'en') state.lang = saved;
    else if (navigator.language && /^zh/i.test(navigator.language)) state.lang = 'zh';
  } catch (e) { /* ignore */ }

  window.I18N = I18N;

  function init() {
    I18N.apply();
    const sel = document.getElementById('lang-select');
    if (sel) {
      sel.value = state.lang;
      sel.title = t('lang.title');
      sel.addEventListener('change', () => {
        try {
          if (typeof App !== 'undefined' && App.state) sessionStorage.setItem('ising.scene', App.state.scene);
        } catch (e) { /* ignore */ }
        I18N.setLang(sel.value);
        location.reload();
      });
    }
    I18N.ready = true;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
