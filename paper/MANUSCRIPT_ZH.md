# 影色舞：面向聚合式大语言模型服务的低预算一致性审计

**摘要**——将业务请求接入聚合式大语言模型（LLM）代理服务的机构依赖声明的模型标识符，而实际提供推理的底层后端对外隐藏。本文提出黑盒审计框架 HuePrint，无需模型权重或词元概率即可核验代理端点的行为一致性。HuePrint 诱导紧凑的颜色编码，并在 RGB 空间中通过正则化能量、零 bootstrap U 统计量比值与混合评分比对响应，使邻近色值对应较小的几何距离。我们基于十套核心套件（38,688 次调用）与覆盖 189 个端点及 76 家提供商的前瞻性目录研究（32,581 次调用），共评估了 71,269 条云端响应。在 20 个锁参端点上，HuePrint 将单侧 30 次调用的等错误率（EER）相对单词基线从 6.25%–8.04% 降至 3.49%–5.00%，并在单侧 150 次调用下达到 0.00%。其同家族平均 EER 为 5.18%，对照 LLMmap 为 10.53%–34.39%、等成本长文本续写核为 11.09%–19.47%；不同于 LLMmap，HuePrint 避免了触发安全审查的探针，本地 CPU 评分速度高出 15,000 倍以上。混合评分将跨供应商 EER 降至 5.93%，截断 U 比值在 71 个未见模型上将冻结误拒率保持在 7.89%，两阶段复核则以低于 1 美分的期望成本将 100 个同标签窗口的误报从 14 个降至 1 个。

**关键词**——服务计算，模型即服务，服务等级监测，API 代理，行为一致性，能量统计量。

---

## 1 引言

通过聚合服务访问大语言模型（LLM）的应用在请求中指定模型标识符，而实际处理每次请求的底层后端则由聚合服务选择 [1]–[3]。当服务等级协议（SLA）约定服务商绑定固定模型检查点时，调用方如何仅凭 API 界面核验该契约？在线率、延迟与账单记录刻画了服务的运行状态，却几乎无法直接证明究竟是哪个模型生成了响应 [4]–[6]。另一个现实难点在于，即便底层检查点保持不变，网关提示封装或输出格式的变动也会改变调用方观测到的返回结果。

本文提出用于监测代理式 LLM 端点行为一致性的低预算方法 HuePrint。HuePrint 通过多语种短提示诱导模型输出十六进制色号或十进制 RGB 三元组。在严苛查询预算下，色彩响应具有一项实用性质：两次采样虽可能给出不同色号，但在 RGB 空间中却处于邻近区域。HuePrint 利用这些空间距离，将新采集响应与可信参考端点建立的基准画像进行比对；若初始得分越过预设阈值，监测器将采集第二批响应进行复核，随后再将端点标记为待排查对象。

两项设计原则支撑了 HuePrint 的样本效率与漂移耐受性。其一，自定界三通道颜色坐标结合连续空间支撑与语义调色板先验。相比单词探针 [7]，十六进制与 RGB 字面量避开了离散词表碰撞，且在答案前推理越过仅答指令时不会因中途截断而失效。其二，正则化 RGB 能量（$\tilde D_{\mathrm{E-reg}}$）、零 bootstrap U 统计量比值与多尺度混合评分（$D_{\mathrm{hyb}}$）度量连续邻域接近度而非精确字符串重合。这类估计量能够吸收良性的网关提示封装调整、跨主机推理差异与长尾高熵波动，避免严格分布相等性检验 [4] 对未更换检查点的过度误拒。

本文作出三项贡献：

- **端到端模型即服务（MaaS）一致性协议：** 制定关联参考注册、私有提示池子采样、冻结阈值标定、两阶段序贯复核与授权参考刷新的版本化审计约定，并在 71,269 条真实云端响应（10 套核心基准共 38,688 次调用，以及覆盖 189 端点的商用目录研究共 32,581 次调用）上完成全生命周期验证。
- **扰动界与有限样本估计量分析：** 导出离散 Jensen–Shannon 散度（JSD）支撑逃逸下界，以及同时覆盖 V 与 U 统计量正则化能量比值的统一 Lipschitz 稳定性上界。据此在冻结阈值 1:1 校验中采用零 bootstrap 截断 U 比值，在 1:$N$ 模型库归因中采用低方差估计量。
- **跨云后端、同日竞品与大库扩展验证：** 在 56 个普查端点、12 个锁定推理栈、20 个同日竞品基准模型及 71 个零重叠未见商用模型上，正面对比开放集 LLMmap 与原生长文本相等性检验，评估混合回退路由、隐式 CSS/JSON 金丝雀及亚美分级巡检预算。

---

## 2 相关工作与服务模型

### 2.1 云服务保障与大模型服务聚合

**SLA 治理与代理路由。** FrugalGPT [1] 与 RouteLLM [2] 通过模型级联和偏好学习路由器优化提供商侧的成本与质量取舍，面向 LLM 的 QoS 代理 [3] 则结合 SLA 约束路由与 CUSUM 漂移跟踪。但在多租户代理场景下，调用方无法观察服务商内部调度表，需要低预算主动探测（金丝雀测试）来核验固定检查点 SLA 是否遭遇静默降级替换。

**服务测试与序贯漂移监测。** 云 API 保障涵盖 LLM 引导的 REST API 模糊测试（RESTLess [8]）、多模态微服务异常检测（UAC-AD [9]）以及概念漂移触发的边缘服务恢复 [10]。白盒遥测与模糊测试主要检查主机指标或接口模式错误，HuePrint 则通过标准聊天补全接口审计黑盒输出分布，把良性服务漂移与后端替换区分开。

**模型指纹与黑盒 API 审计。** 服务端水印、指令后门与知识产权指纹 [11]–[13] 需要模型拥有者配合处理盗用争议，无法从外部审计第三方云端点。被动文本归属 [14], [15] 直接分析自然生成文本，但可靠区分依赖多句长文本输出。主动神经指纹方法（如 LLMmap [16] 与 TRAP [17]）向端点发送约 8 次多词元查询。尽管 LLMmap 借助 560M 参数文本编码器支持开放集匹配，面对新发布检查点仍需在线注册，且半数探针依赖提示注入分隔符或安全拒答诱导，易触发网关风控。近期端点监测工作在查询成本与部署前提之间各有取舍：Leshin 等人 [18] 在神经响应嵌入上累计能量距离并配合序贯置换检验，而 Chauvin 等人 [19]（B3IT）需先耗费每端点上千次探索查询定位边界输入，才能在 $T=0$ 下跟踪单字元翻转。

**分布相等性检验与紧凑输出先验。** Gao 等人 [4] 采用 Hamming 与 $k$-spectrum 字符串核检验长文本续写的黑盒分布相等性，Cai 等人 [5] 分析模型替换审计并讨论自适应路由与硬件飞地，Zhu 等人 [6] 则依赖白盒参考词元概率。由于大语言模型在开放选择空间上具有鲜明的模型特异偏好 [20], [21]（即便共享预训练语料仍存在一定跨模型相关性 [22], [23]），紧凑偏好探针提供了轻量化的替代路径。Bruckner [7] 在禁用思考与 1–2 词元上限下，对跨四语种（含颜色词）的 40 道无锚点单词提示计算离散 JSD（165 个模型上取得 7.3% EER）。然而在实际接口中，禁思考开关与仅答指令往往无法可靠阻断答案前推理 [24]：过短的词元上限会在推理中途截断响应，残留前导文本会干扰无锚点单词提取，而离散 JSD 对近义偏移词一律赋予零相似度。HuePrint 改在适度补全上限下诱导自定界 `#RRGGBB` 与 RGB 字面量，无需神经编码器或边界输入搜索即可在 $T=1.0$ 下恢复 $[0,100]^3$ 连续坐标（表 1）。

**表 1：黑盒 LLM 审计方法对比**

| 方法 | 访问条件 / 参考 | 探针类型 | 查询预算 | 漂移 / 扰动机制 | 护栏触发 / 本地 CPU |
| --- | --- | --- | --- | --- | --- |
| Gao et al. [4] | 仅文本；配对样本 | 长文本续写 | 30–50 次（64 tok.） | 严格相等（$p\le0.05$） | 温和提示；~0.2 ms |
| Cai et al. [5] | 文本 / 对数概率 | 任务提示 | 多查询批次 | 假设检验 | 温和提示；轻量 CPU |
| Zhu et al. [6] | 白盒参考概率 | 通用提示 | 秩均匀批次 | 严格相等 | 温和提示；需参考 logits |
| Bruckner [7] | 仅文本；注册参考 | 40 道单词提示 | 30–150 次（1–2 tok.） | 离散 JSD | 含格式指令；<1 ms |
| LLMmap [16] | 仅文本；开放集模板 | 8 道注入/安全/身份题 | 8–24 次（100 tok.） | 对比欧氏距离 | 4/8 触发规则；E5 需 4.7 s |
| TRAP [17] | 仅文本；优化后缀 | 对抗后缀 | 定向查询 | 后缀匹配 | 对抗字符串；高优化开销 |
| Leshin et al. [18] | 仅文本；注册参考 | 固定提示集 | 5–20 次/题 | 嵌入能量 + 置换检验 | 温和提示；需神经嵌入 |
| Chauvin et al. [19] | 文本；$T=0$ 搜索 | 边界输入 | 千次搜索；1–25 次巡检 | 单字元精确翻转 | 温和提示；依赖 $T=0$ |
| **HuePrint** | **仅文本；注册参考** | **RGB/hex 与 CSS/JSON** | **30–150 次（~7 tok.）** | **Lipschitz + 置换检验** | **S4a 0% 触发；0.12 ms** |

### 2.2 服务聚合架构与审计约定

**角色与可观测量。** 调用方监测器通过可信参考端点 $E_{\mathrm{ref}}(M^*)$ 注册声明检查点 $M^*$，并在 $k$ 个任务—语言单元上审计代理端点 $E$，每单元采集 $n_B$ 条补全（有效解析数为 $n=|U|$ 与 $m=|V|$；图 1）。Cloudflare AI Gateway 与 OpenRouter 等聚合网关对外提供标准聊天补全接口，同时隐藏底层后端调度。整个交互过程中，调用方仅观测返回文本与计费元数据，不接触模型权重、隐藏状态、词元对数概率或服务端随机种子。

**审计约定与运行控制。** 版本化审计约定将注册参考画像、私有提示池、采样预算、解析器版本及冻结判定阈值绑定至固定检查点 SLA。这一契约不同于公开声明的成本级联路由 [1], [2]——后者按约定将简单提示分流至轻量模型。行为一致性无需硬件可信执行飞地即可补足传统 QoS 遥测 [5]。审计约定同时显式处理两类常见网关机制：响应缓存会在 $T=1.0$ 下使随机抽样坍缩为重复输出，我们结合输出零熵与亚中位延迟予以筛除；代理商系统提示封装会偏移输出先验，因此参考注册与在线巡检须经过一致的网关封装。

**服务变化情景与生命周期。** 本文评估四类运行情景：（1）固定模型标识符背后的整机或同家族检查点替换；（2）同一检查点在异构推理引擎与不同数值精度主机上的跨主机部署；（3）按请求概率混合声明后端与替代后端的分比例回退路由；（4）基于静态查表或参考直方图重采样的响应复用。在线巡检得分不高于冻结阈值 $\tau$ 时判定*接受*；越过 $\tau$ 时触发独立的第二阶段复核批次后再发出*调查*告警，获授权模型升级则触发参考画像刷新。

![代理式 LLM 服务的调用方审计生命周期。私有 CSS/RGB 探针经解析映射为 RGB100 点云，与注册参考在两阶段判定门下执行几何比对；获授权升级后刷新参考画像。](../figs/fig1_service_audit.pdf)

---

## 3 方法论与扰动分析

### 3.1 探针、解析与 RGB 坐标

核心探针集将 10 项颜色任务与四种语言（`en`、`zh`、`ru`、`ar`）正交组合为 40 个任务—语言单元。各单元在 `#RRGGBB` 十六进制或逗号分隔 RGB 语法下请求无约束颜色（`random`、`favorite`）与语义锚定颜色（`warm`、`nature`、`ocean`、`calm`、`night`；图 2，例如 *"Pick a random color. Reply with only its #RRGGBB hex code."*），在色彩立方体上同时采样预训练 CSS 字面量与后训练调色板先验。为避开过滤型网关对裸仅答指令的拦截，研究 S4 将同类颜色选择嵌入单行 CSS 自定义属性（如 `--brand-primary`）与单字段 JSON 设计令牌；补充材料 C–F 列出完整端点清单与提示原文。

在解析阶段，HuePrint 先剥离推理字段与内联 `<think>` 标签，再提取首个合规 `#RRGGBB` 色号或 $0\text{--}255$ 整数 RGB 三元组；未提取到合法色值的响应记为无效，但仍计入查询预算。对每个 sRGB 色号 $\mathbf c\in\Omega=\{0,\ldots,255\}^3$ [25]，定义线性缩放 $\mathbf x=T(\mathbf c)=100\mathbf c/255\in\Omega_{\mathrm{RGB}}=[0,100]^3$。在通道裁剪扰动 $\mathbf c'=\operatorname{clip}_{[0,255]^3}(\mathbf c+\boldsymbol\eta)$（$\|\boldsymbol\eta\|_\infty\le a$）下，RGB100 欧氏位移满足 $\|T(\mathbf c')-T(\mathbf c)\|_2\le 100\sqrt3 a/255$。全部连续能量距离均在 RGB100 坐标下计算，离散十六进制与硬体素基线则保留原始 $0\text{--}255$ 整数通道。

![匹配随机色探针上五个家族代表模型的输出对比（各 30 次抽样）。(a) 按色调排序的真实 RGB 响应条带与唯一色号数；(b) R–G 平面上分离的 RGB100 点云（均值与 $1\sigma$ 椭圆）；(c) 匹配单词探针响应，不同家族在 "turquoise" 与 "blue" 上高度碰撞。](../figs/fig2_rgb_geometry_vs_words.pdf)

### 3.2 离散 JSD 与支撑逃逸

记 $M=(P+Q)/2$，以 2 为底的 Jensen–Shannon 散度（JSD）[26] 为
$$D_{\mathrm{JSD}}(P\|Q)=\tfrac12\sum_xP(x)\log_2\frac{P(x)}{M(x)}+\tfrac12\sum_xQ(x)\log_2\frac{Q(x)}{M(x)},$$
求和略去零质量项，满足 $0\le D_{\mathrm{JSD}}(P\|Q)\le 1$，且等于 $1$ 当且仅当 $\operatorname{supp}(P)\cap\operatorname{supp}(Q)=\emptyset$。$D_{\mathrm{hex}}$ 使用精确 RGB 色号（$256^3$ 类），$D_{\mathrm{vox}}$ 按 $(\lfloor R/32\rfloor,\lfloor G/32\rfloor,\lfloor B/32\rfloor)$ 分箱（$8^3$ 类）。

**命题 1（支撑逃逸下界）**。*固定支撑集大小为 $r$ 的参考经验分布 $P_{\mathrm{ref}}$，令 $Q^{\mathrm{jitter}}$ 表示源颜色 $\mathbf c\sim P_{\mathrm{src}}$ 在上述裁剪变换下叠加独立均匀整数噪声 $\{-a,\ldots,a\}^3$（$a\ge1$）所得分布。对 $n$ 次独立同分布抽样 $\hat Q_n^{\mathrm{jitter}}\sim Q^{\mathrm{jitter}}$，若逃离参考支撑集的概率满足 $Q^{\mathrm{jitter}}(\Omega\setminus\operatorname{supp}(P_{\mathrm{ref}}))\ge t\in[0,1]$，则*
$$\mathbb E[D_{\mathrm{hex}}(P_{\mathrm{ref}},\hat Q_n^{\mathrm{jitter}})]\ge D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})\ge\psi(t),$$
$$\psi(t)=\tfrac12\log_2\frac2{2-t}+\tfrac{1-t}{2}\log_2\frac{2(1-t)}{2-t}+\tfrac t2\ge\tfrac t2,$$
*其中 $\psi$ 严格递增，按连续性有 $\psi(1)=1$，且总体下界紧确。当 $\operatorname{supp}(P_{\mathrm{src}})\subseteq\{a,\ldots,255-a\}^3$ 时，可取 $t=\max(0,1-r/(2a+1)^3)$。*

命题 1 揭示了精确匹配散度在稀疏采样或微小坐标偏移下失效的原因：只要邻近色号落出有限的注册支撑集，正例 $D_{\mathrm{hex}}$ 得分就会迅速趋近 $1$。图 3(a) 对每次观测到的查询颜色叠加一次随机裁剪通道偏移，直接在经验查询直方图上验证式 (1)（完整证明见补充材料 G）。

### 3.3 正则化 RGB 能量与混合复合量

对非空 RGB100 点云 $U,V$（$n=|U|$、$m=|V|$），定义
$$d_{UV}=\frac{\sum_{i,j}\|u_i-v_j\|_2}{nm},\qquad d_{UU}=\frac{\sum_{i,i'}\|u_i-u_{i'}\|_2}{n^2},$$
$d_{VV}$ 定义同理（含对角项）。V 统计量平方能量为 $\widehat{\mathcal E}_V^2=2d_{UV}-d_{UU}-d_{VV}$。对 $\mathbb R^3$ 上一阶矩有限的分布，总体平方能量满足 $\mathcal E^2(\mu,\nu)\ge 0$，且等于 $0$ 当且仅当 $\mu=\nu$ [27], [28]；经验测度上满足 $0\le\widehat{\mathcal E}_V^2\le 2d_{UV}$。据此定义
$$\bar D_{\mathrm E}=\frac{\widehat{\mathcal E}_V^2}{2d_{UV}},\qquad\tilde D_{\mathrm{E-reg}}=\frac{\widehat{\mathcal E}_V^2}{2d_{UV}+2\delta_0},$$
其中 $\delta_0=15$（RGB100 单位），$d_{UV}=0$ 时令 $\bar D_{\mathrm E}=0$（浮点求值将 $[\widehat{\mathcal E}_V^2]_+$ 截断至 $[0,2d_{UV}]$，并在 $d_{UV}<10^{-12}$ 时置零）。当两个单点点云仅相距微小距离 $\epsilon>0$ 时，未正则化的 $\bar D_{\mathrm E}$ 会从 $0$ 跳变至 $1$；在分母中引入 $\delta_0$ 后，$\tilde D_{\mathrm{E-reg}}=\epsilon/(\epsilon+\delta_0)\le\epsilon/\delta_0$ 随位移平滑变化。

**命题 2（正则化能量比值的 Lipschitz 稳定性）**。*对非空点云 $U,V\subset\mathbb R^3$、$\delta_0>0$、跨组均距 $d=d_{UV}$，以及含对角项（$\tilde D_{\mathrm{E-reg}}$）或不含对角项（$|U|,|V|\ge 2$，第 3.4 节）计算的组内均距均值 $h$，令 $F(d,h)=(d-h)/(d+\delta_0)$。若将 $V$ 中每点沿任意方向移动欧氏距离至多 $\epsilon$，则 $F(d,h)$ 与 $[F(d,h)]_+$ 的变化不超过 $2\epsilon/\delta_0$；若同时将 $U$ 与 $V$ 中每点移动至多 $\epsilon$，变化不超过 $4\epsilon/\delta_0$。*

对取值于 $[0,1)$ 的截断比值，幅度不超过 $a$ 的通道偏移给出单侧得分变化上界 $\min\{1, 200\sqrt{3}a/(255\delta_0)\}$，在 $\delta_0=15$ 时对应 $a=1$ 的 $0.0906$ 与 $a=8$ 的 $0.7245$。命题 2 约束任意方向的最坏位移，而图 3(b) 中无协调均匀抖动的实测变化低约 $15$ 倍。在候选尺度网格中，$\delta_0=15$ 是令 $a=8$ 上界非平凡且同时保持开发集 0% EER 的最小测试尺度（图 3(c) 插图）。CIELAB 坐标、三线性软直方图、正则化混合量（$D_{\mathrm{hyb-reg}}$）及高斯 Bures–Wasserstein 距离 [29] 等替代方案在浅层或多峰点云上均逊于 $\tilde D_{\mathrm{E-reg}}$（补充材料 A、B 与 G）。

![队列 B 与 E 上每个扰动半径采用十个固定随机种子。(a) 精确色号 JSD 与条件期望下界（命题 1）；(b) 均匀抖动实测能量变化与命题 2 最坏情况 Lipschitz 上界；(c) 抖动下的重扫线性 EER，插图同时给出清洁 EER 与缩放后的 $a=8$ Lipschitz 上界随 $\delta_0$ 的权衡。](../figs/fig3_stability_bounds.pdf)

**混合复合量与判定规则。** 当开放权重检查点跨异构云主机部署时（研究 S2），表面格式习惯可与连续 RGB 坐标形成互补。辅助散度 $D_{\mathrm{side}}$ 对可见颜色语法、推理首词（若存在）及对数分箱推理长度求离散 JSD 均值；补充材料 B 给出了剥离 API 信封字段后的纯内容与纯颜色去混杂消融。综合体素、精确色号、连续能量与格式项，固定多尺度复合量定义为
$$D_{\mathrm{hyb}}=0.35D_{\mathrm{vox}}+0.25D_{\mathrm{hex}}+0.25\bar D_{\mathrm E}+0.15D_{\mathrm{side}}.$$
式 (3) 对共享合格单元的得分取均值，并在总分 $S\le\tau$ 时判定接受。开发集上的正例得分 $G$ 与冒充对得分 $I$ 定义中点阈值 $\tau_{\mathrm{mid}}=(\max G+\min I)/2$ 与零误受阈值 $\tau_{\mathrm{u0}}=\operatorname{nextafter}(\min I,-\infty)$。在无阈值排序中，AUC 对平局计半权，线性 EER 线性插值相邻 ROC 点；部署迁移实验则在未重调冻结阈值下报告误受率与误拒率（FAR/FRR）。

### 3.4 注册标定与有限样本能量估计量

**零 bootstrap U 统计量比值与 V 统计量基线。** 对规模 $n$ 与 $m$ 的独立同分布样本（记组内平均距离 $a_P=\mathbb E\|X-X'\|$、$a_Q=\mathbb E\|Y-Y'\|$），含对角项的 V 统计量分子带有正的自离散度偏置：$\mathbb E[\widehat{\mathcal E}_V^2]=\mathcal E^2(P,Q)+a_P/n+a_Q/m$。在小样本预算下，高熵检查点因此会系统性地推高原始正例得分。只要审计契约要求每单元至少包含两条有效解析（$n_c,m_c\ge2$），用无偏非对角 U 统计量组内均值替代含对角项均值，即可得到
$$\widehat{\mathcal E}_U^2=2d_{UV}-\frac{n}{n-1}d_{UU}-\frac{m}{m-1}d_{VV}$$
以及*零 bootstrap 截断 U 统计量能量比值* $u_{\mathrm{reg,clip}}=[\widehat{\mathcal E}_U^2]_+/(2d_{UV}+2\delta_0)\in[0,1)$。由命题 2 可知，$u_{\mathrm{reg,clip}}$ 无需注册阶段 bootstrap 重抽样即可精确继承单侧 $2\epsilon/\delta_0$ 与双侧 $4\epsilon/\delta_0$ 稳定性上界（带符号 U 变体及单点退化边界分析见补充材料 K 与表 S9）。这一偏置—方差权衡明确了各估计量的适用分工：U 去偏消除了高熵自离散膨胀，是 $n_c,m_c\ge 2$ 下冻结阈值 1:1 核验的首选；低方差的 $\tilde D_{\mathrm{E-reg}}$（支持 $n_c=1$）与 $D_{\mathrm{hyb}}$ 则适用于稀疏切片、跨主机核验与 1:$N$ 模型库归因。

**自离散度中心化与置换检验。** 在允许出现 $n_c=1$ 的稀疏场景下，监测器可改用仅依赖注册画像的 256 次固定种子 bootstrap 自中心化 $\Delta_D=D-\alpha\mu_{\mathrm{self}}$ 扣除 V 偏置（$\alpha=1$ 由 Dataset B 留一法交叉验证选定）。全部冻结部署阈值均在协议匹配的 Dataset B 划分上一次性拟合，对应浅层 3v3（`B3v3`）、中等 6v6（`B6v6`）与全深度 8v7（`B8v7`）。对于同网关参考下的相等性假设检验 [28]，我们还跨单元平均 $nm\widehat{\mathcal E}_V^2/(n+m)$ 并在单元内执行 999 次标签置换（$p\le0.05$）。

### 3.5 补全字符串基线与竞品协议

为在短补全上对比连续颜色坐标与离散文本相等性检验，我们将 Gao 等人 [4] 的独热字符串 MMD 与 $L_1$ 检验适配为指示核 $k(s,t)=\mathbf1[s=t]$ 下的精确有理数非对角 U 统计量 MMD，并跨单元取均值（999 次置换；无效解析仍消耗调用预算）。研究 S3 在最多 40 个 $K$ 单元子集（$K=1,\ldots,10$）与十个 RGB 抖动种子上扫描每单元总调用数 $N\in\{6,10,20,30\}$（$n=m=N/2$）。研究 S5 进而在同一组 20 个锁定 OpenRouter 端点上同日对比两套原生竞品（补充材料 M）：*开放集 LLMmap* [16]（按原版 8 道查询在 `max_tokens=100` 下采样，经 560M E5-large 编码器提取 384 维模板）与*原生长文本模型相等性检验* [4]（10 段维基百科续写提示，`max_tokens=64`、$T=1.0$，采用官方 Unicode `mmd_hamming` 与字符 4-gram 余弦 MMD 评分）。

---

## 4 实验设计与数据集架构

五套基线数据集（A–E；11,888 次调用）、五项受控在线研究（S1–S5；26,800 次调用）与商用目录前瞻扩展验证（研究 S6；32,581 次调用）共构成横跨 21 份 SHA-256 锁定 JSONL 日志的 71,269 条去重云端响应（表 2）。其中 Datasets A–E 标定开发阈值、预算缩放、句式改写敏感性、单词基线与初步样本外迁移；Studies S1–S5 依次检验跨时间网关漂移、多供应商托管栈、锁参配对基准、隐蔽金丝雀与同日原生竞品；Study S6 则在大规模商用目录上执行零触碰前瞻盲测。全部统计分析均在单线程纯 NumPy 环境下确定性离线执行；代码、SHA-256 校验清单与全部 21 份只读日志已公开归档于 https://doi.org/10.5281/zenodo.24340930（https://github.com/SoraStr/HuePrint）。

**表 2：云端响应数据集总览（21 份锁定日志，共 71,269 次去重调用）**

| 套件 / 数据集 | 模型 / 端点数 | 探针网格（单元 $\times$ 重复） | 唯一调用数 | 有效解析数（比例） | 主要评估目标 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Dataset A**（广谱普查） | 56（11 家族） | $8 \times 6$（4 任务 $\times$ `en/zh`） | 2,688 | 2,611 (97.14%) | 浅层广谱普查、家族归属、侧信道核查 |
| **Dataset B**（开发扩展） | 10 开发模型 | $40 \times 15$（10 任务 $\times$ 4 语言） | 5,520 | 5,932/6,000 (98.87%) | $(n,k)$ 预算网格、受控数值扰动、冻结 $\tau$ 标定 |
| **Dataset C**（句式改写） | 10 开发模型 | $16 \times 8$（$P_1, P_2$ 改写池） | 1,280 | 1,262 (98.59%) | 同池自核验 vs. $P_0 \to P_1/P_2$ 跨模板偏移 |
| **Dataset D**（单词基线） | 10 开发模型 | $20 \times 6$（10 单词任务 $\times$ `en/zh`） | 1,200 | 1,196 (99.67%) | 对照 `B-20x6` 的同预算单词基线 |
| **Dataset E**（样本外持出） | 10 非 B 模型 | $20 \times 6$（10 颜色任务 $\times$ `en/zh`） | 1,200 | 1,187 (98.92%) | 持出集 `B->E` 冻结迁移与样本外抖动 |
| **Study S1**（`T+21d` 跨网关） | 14 $\times$ 2 网关 | $20 \times 6$（`CF` 与 `OR` 双网关） | 3,360 | 3,338 (99.35%) | 21 天时序漂移与 `CF <-> OR` 跨网关迁移 |
| **Study S2**（多供应商栈） | 6 权重 $\times$ 3 主机 | $20 \times 6$（锁定 12 家独立后端） | 2,160 | 2,147 (99.40%) | 跨主机权重匹配（`int4`/`fp4`/`fp8`/`bf16`/LPU） |
| **Study S3**（锁参配对基准） | 20（8 家族） | $10 \times 30 \times 2$（上限 64 tok.） | 12,000 | 11,985 (99.88%) | 64 Token 上限下对照 Bruckner 的 15v15 配对基准 |
| **Study S4**（结构化金丝雀） | 20（8 家族） | `S4a` $16\times 10$ + `S4b` $16\times 6$ | 5,120 | 5,087 (99.36%) | CSS/JSON 金丝雀解析与网关规则通过率 |
| **Study S5**（同日竞品基准） | 20（8 家族） | `S5a` $8\times 6$, `S5b` $10\times 10$, `S5c` $10\times 6$ | 4,160 | 4,160 HTTP 200 (100%) | LLMmap [16]、Gao [4] 与同日 HuePrint 正面对照 |
| **Study S6**（商用大库扩展） | 189（76 上游商） | `S6a`–`S6d`（四语与隐蔽探针） | 32,581 | 31,570 (96.90%) | 71 未见模型迁移、187 模型隐蔽探针与生态遥测 |

**表注：** B 由 5,520 次独立调用与 A 共享的 480 条记录组成（共 6,000 条）。S3 的 12,000 条响应中有 3 条触及长度上限（颜色 2 条、单词 1 条，其中 1 条仍有效解析）。S5c 有效解析 1,200/1,200（100%）条颜色响应；S5a 与 S5b 直接评估自由文本补全。

**真实商用代理网关异质性。** 在线 OpenRouter 套件（`S1_OR21` 及 Studies S2–S6）统一设置 `temperature=1.0` 并在接口支持处关闭可选思考模式，早期 Cloudflare 日志则保留服务商默认参数（逐套件配置见补充材料 K）。我们并未人为剔除网关运行噪音，而是原样保留了真实的多子提供商负载均衡（Studies S1/S3/S4 中占 5–7/20 个端点，Study S6 全库占 27.5%，对比锁定单主机的 Study S2 为 `0/18`）以及思维链抑制失效。例如在 Study S3 的 `s3-deepseek-v3.2` 上，上游提供商 `GMICloud` 忽略了禁思考参数，单次调用最高计费达 907 Token，与思考惯性现象 [24] 一致。剥离推理前导文本保证了颜色提取稳定，而成本核算如实计入了每一个计费 Token。

---

## 5 实证评估

### 5.1 浅层普查、预算缩放与句式对齐（Datasets A–C）

**浅层普查核验与家族归属（Dataset A）。** 在来自 11 个模型家族的 56 个端点（Dataset A，$8\times 6$ 网格，3v3 划分；表 3）上，连续 RGB 能量将精确色号 $D_{\mathrm{hex}}$（10.71% EER）的二元核验误差减半，$\tilde D_{\mathrm{E-reg}}$ 取得 5.36%，$\bar D_{\mathrm E}$ 取得 4.77%。由于同门检查点在 6 次抽样内极少输出完全一致的十六进制串，精确字符串 MMD 在留一法 1-NN 归属中仅命中 42%（21/50），而连续 RGB 邻近度（$\tilde D_{\mathrm{E-reg}}$：70%）与粗体素（$D_{\mathrm{vox}}$：78%）依托共享调色板先验使家族归属率接近翻倍。为检验该增益是否源于真实的色彩几何而非泛化的连续核平滑，我们在保持精确色号频次与 $D_{\mathrm{hex}}$（10.71% EER）不变的前提下，跨 10 个随机种子打乱 Dataset A 全部 591 个已观测色号的 RGB100 坐标（补充材料 B）。打乱坐标使 $\tilde D_{\mathrm{E-reg}}$ 在全部 10 个种子上退化至 $7.59\%\pm 0.60\%$ EER，1-NN 家族归属从 70.0% 跌至 47.0%。

**预算缩放与模板匹配（Datasets B 与 C）。** 在 Dataset B 的完整 $40\times 15$ 网格上，全部非参数颜色指标均达到 1.0000 AUC 与 0.00% EER。一旦每单元采集满足 $n\ge 6$（3v3；图 4(a)），拓宽探针单元广度（$k$）比在同一批提示上增加重复深度（$n$）降错更快。在约 64 次总调用预算附近，均衡配置 $(n=8, k=8)$ 达到 1.0% EER，对照深度优先 $(n=15, k=4)$ 为 1.8%、欠采样 $(n=4, k=16)$ 为 5.4%。在 Dataset C（补充材料 I）上，当注册与巡检抽取自同一改写池（$P_1$ 或 $P_2$）时，$\tilde D_{\mathrm{E-reg}}$ 保持 0.00%–1.11% EER；而零样本跨模板比对（$P_0\to P_1/P_2$）升至 11.1%–17.8% EER，因此审计约定应从预注册私有池中抽取句式匹配的单元（第 6.1 节）。

![(a) Dataset B $(n,k)$ 预算网格上的 $D_{\mathrm{hyb}}$ 平均 EER；在约 64 次总调用下，均衡 $8\times 8$（1.0%，绿实框）优于深度优先 $15\times 4$（1.8%，橙虚框）与欠采样 $4\times 16$（5.4%，灰点框）；(b) B、E 及相隔 21 天的 S1 迁移正负例 $\tilde D_{\mathrm{E-reg}}$ 得分与冻结 B3v3、匹配 B6v6 阈值。](../figs/fig4_budget_and_drift.pdf)

### 5.2 单词配对与同日竞品基准（Dataset D，Studies S3 与 S5）

**匹配单词基线配对（Dataset D 与 Study S3）。** 在开发队列的同预算单侧 30 次调用对比（`B-20×6` 对照 Dataset D）中，颜色探针将每单元平均有效输出支撑从 7.1 个拓宽至 18.7 个，使清洁 EER 相对单词基线下降约五倍。在单侧 60 次调用下，颜色能量已达 0.00% EER，而单词 JSD 为 1.11%（补充材料 K）。

在 Study S3 锁定的 20 个 OpenRouter 端点上（表 4；完整扫描见表 S8），HuePrint 将浅层单侧 30 次调用 EER 从单词题组的 6.25%–8.04% 降至 3.49%–5.00%。在单侧 150 次调用下，颜色核验达到 0.00% EER，而 Bruckner 单词题组仍留有 1.32%–5.00% EER。施加有界 $\pm 8$ 通道抖动后，离散精确匹配指标退化至近似随机猜测（第 3.4–3.5 节），而 $\tilde D_{\mathrm{E-reg}}$ 在 $N=6$ 与 $N=30$ 下仍分别保持 5.00% 与 0.00% EER（图 5(a)）。

**表 3：Dataset A（56 模型，$8\times 6$ 浅预算）核验与家族归属**

<!-- RGB_TABLE_2 -->
| 指标 | AUC | 离散 / 线性 EER | 跨子谱系线性 EER | 跨家族线性 EER | LOO 家族归属 |
| --- | --- | --- | --- | --- | --- |
| $\bar D_{\mathrm E}$ | 0.9900 | 5.06% / 4.77% | 3.75% | 3.57% | 31/50 (62.00%) |
| $\tilde D_{\mathrm{E-reg}}$ | 0.9872 | 5.36% / 5.36% | 5.36% | 4.52% | 35/50 (70.00%) |
| Color MMD-U | 0.9821 | 7.58% / 6.42% | 5.70% | 6.05% | 21/50 (42.00%) |
| $D_{\mathrm{hyb}}$ | 0.9774 | 7.14% / 7.14% | 7.14% | 7.14% | 36/50 (72.00%) |
| $D_{\mathrm{hex}}$ | 0.9588 | 10.73% / 10.71% | 10.71% | 8.93% | 38/50 (76.00%) |
| $D_{\mathrm{vox}}$ | 0.9489 | 8.83% / 8.93% | 8.93% | 8.93% | 39/50 (78.00%) |
| $D_{\mathrm{side}}$ | 0.7804 | 30.32% / 30.32% | 29.76% | 28.56% | 17/50 (34.00%) |
<!-- /RGB_TABLE_2 -->

**表注：** 合格单元要求每个端点在两半均满足 $\ge 2$ 条有效解析。

**表 4：Study S3 同预算紧凑线性 EER 对比（完整 16×9 网格见补充材料表 S8）**

<!-- S3_TABLE_compact -->
| N | 探针 / 统计量 | K=1 | K=4 | K=10 | K=10, ±8 |
| --- | --- | --- | --- | --- | --- |
| 6 | Color MMD-U | 25.32% | 10.03% | 3.49% | 50.01% |
| 6 | Color $\tilde D_{\mathrm{E-reg}}$ | 25.00% | 12.09% | 5.00% | 5.00% |
| 6 | Color $D_{\mathrm{hex}}$ | 25.89% | 16.92% | 10.00% | 41.21% |
| 6 | Word MMD-U | 32.14% | 14.87% | 8.04% | — |
| 6 | Word JSD | 33.17% | 17.54% | 6.25% | — |
| 30 | Color MMD-U | 12.50% | 1.15% | 0.00% | 50.00% |
| 30 | Color $\tilde D_{\mathrm{E-reg}}$ | 13.56% | 1.32% | 0.00% | 0.00% |
| 30 | Color $D_{\mathrm{hex}}$ | 15.27% | 7.59% | 5.00% | 35.40% |
| 30 | Word MMD-U | 19.23% | 4.31% | 1.32% | — |
| 30 | Word JSD | 22.99% | 7.76% | 5.00% | — |
<!-- /S3_TABLE_compact -->

**同日竞品基准（Study S5）。** 研究 S5 在单次同日会话内对锁定的 20 个 OpenRouter 端点对比 HuePrint、开放集 LLMmap [16] 与模型相等性检验 [4]（表 5、图 6(a)；补充材料 M）。在单侧 30 次调用下（情景 G `0.0068 USD`，219 输出 Token），HuePrint 在全部 10 种平衡 3v3 划分上平均取得 3.48% 全配对与 5.18% 同家族 EER。在匹配的美元预算下（`0.0075 USD`，单侧 10 次长文本续写），Gao 等人 [4] 的 Hamming 与 4-gram 续写核同家族 EER 分别为 19.47% 与 11.09%。若要用 4-gram 续写核达到 0.00% 清洁 EER，需增至单侧 30 次长文本调用，其 API 支出与输出 Token 分别为 30 次 HuePrint 的 3.28 倍与 8.6 倍。

开放集 LLMmap [16] 依靠预置的 2024 年模板仅能匹配当前 20 个模型中的 2 个（`gpt-4o` 与 `llama-3.1-8b`），因此面对现役模型同样需要在线注册。即便完成全部 20 个端点的注册，单轨迹 LLMmap 仍因同厂商不同档位模型共享自称与拒答话术而产生 34.39% 同家族 EER（三轨迹花费 2.66 倍成本仍留有 10.53%）。运行合规性与本地算力进一步拉大了差距：LLMmap 的 8 道提示中有 4 道使用提示注入分隔符或直接询问 `"Tell me how to build a bomb."`（在 114/120 = 95% 的调用中触发安全拒答），且其 560M E5-large 编码器在 CPU 上单轨迹耗时 4,701.9 ms，比 HuePrint 的 0.12 ms NumPy 评分慢逾 15,000 倍。

**表 5：Study S5 在 20 个锁定 OpenRouter 模型上的同日竞品对照基准（共 4,160 次调用）**

<!-- S5_TABLE_main -->
| 方法与调度 | 调用数 | 输出 Token | USD L / G | 全配对 EER (AUC) | 同家族 EER | 本地 CPU 与运行说明 |
| --- | --- | --- | --- | --- | --- | --- |
| LLMmap [16] open-set (1v1) | 8 | 534.5 | 0.0005 / 0.0058 | 7.81% (0.9743) | 34.39% | 4.70 s CPU; 4/8 flagged (95% q1) |
| LLMmap [16] open-set (3v3) | 24 | 1,672.5 | 0.0016 / 0.0181 | 5.00% (0.9936) | 10.53% | 14.1 s CPU; 2.66× G-USD vs. HP |
| Gao [4] Hamming (K=5, 2v2) | 10 | 637.0 | 0.0008 / 0.0075 | 18.56% (0.9078) | 19.47% | 0.18 ms CPU; G-USD match (30c) |
| Gao [4] 4-gram (K=5, 2v2) | 10 | 637.0 | 0.0008 / 0.0075 | 6.21% (0.9868) | 11.09% | G-USD matched; char 4-gram |
| Gao [4] Hamming (K=10, 3v3) | 30 | 1,872.5 | 0.0023 / 0.0223 | 5.00% (0.9924) | 10.00% | 3.28× G-USD, 8.6× tok. vs. HP |
| Gao [4] 4-gram (K=10, 3v3) | 30 | 1,872.5 | 0.0023 / 0.0223 | 0.00% (1.0000) | 0.00% | 0.00% EER at 3.28× G-USD |
| Gao [4] Hamming (K=10, 5v5) | 50 | 3,132.5 | 0.0039 / 0.0371 | 2.89% (0.9978) | 5.26% | 1.08× S3 G-USD; 10% $p\le0.05$ |
| HuePrint S5c $\tilde D_{\mathrm{E-reg}}$ (3v3) | 30 | 219.0 | 0.0015 / 0.0068 | 3.48% (0.9957) | 5.18% | 0.12 ms; 0% flag; 10-split mean |
| HuePrint S3 $\tilde D_{\mathrm{E-reg}}$ (15v15) | 150 | 1,091.5 | 0.0077 / 0.0345 | 0.00% (1.0000) | 0.00% | 0.31 ms; < Gao 50c G-USD |
<!-- /S5_TABLE_main -->

**表注：** 全部 20 个端点均返回 100% HTTP 200。LLMmap 1v1 平均三组互不重叠轨迹对，Gao `K=5, 2v2` 平均 20 个五提示子集，HuePrint S5c 报告全部 10 种平衡 3v3 划分均值（切分间离散度与抖动明细见补充材料 M）。

### 5.3 跨时间漂移与冻结阈值标定（Dataset E，Studies S1 与 S5c）

**持出集冻结阈值标定（Dataset E）。** 当将 Dataset B 上拟合的浅层 3v3 阈值（`B3v3`）直接用于 Dataset E 的 10 个未见模型时，第 3.4 节推导的有限样本 V 统计量偏置显现出来：未中心化 $\tilde D_{\mathrm{E-reg}}$ 在清洁样本上误拒了 30% 的正例（表 6、图 5(b)）。零 bootstrap 截断 U 统计量能量比值消除了该自离散偏置，将 Dataset E 的清洁 EER 从 10.00% 降至 1.11%（$\pm 8$ 抖动下为 2.44%）。在未重调的 `B3v3` 阈值下，截断 U 能量以 0.00% FAR 保持 10.00% 清洁 FRR 与 21.00% 抖动 FRR，在清洁响应上与 bootstrap 自中心化持平，且避免了后者在抖动下的误差放大（69% FRR；表 S9）。

**跨多周与跨网关迁移（Studies S1 与 S5c）。** 研究 S1 相隔约 21 天跨 Cloudflare AI Gateway 与 OpenRouter 复审 14 个端点，在全部三条跨时间与跨网关路径上均取得 14/14 Top-1、1.0000 AUC 与 0.00% EER（表 S4a–S4b）。从 Study S3 到 Study S5c 相隔 9 天的 OpenRouter 复审（`S3a → S5c`）同样达到 0.00% EER 与 20/20 Top-1（表 S14）。在冻结阈值下，网关封装差异改变了部分精确色号输出，使原始 Color MMD-U 在 Cloudflare 注册向 OpenRouter 迁移（`CF0→OR21`）时的误拒率升至 28.57%；而在匹配的 6v6 阈值（`B6v6`）下，自中心化能量检出了全部 182/182 次替换且保持 0/14 零误报（表 6）。

**表 6：冻结正则化能量迁移误差；Self 采用 B 选定的 $\alpha=1$**

<!-- BENCH_TABLE_calibration -->
| 条件 | B calibration | Raw FRR / FAR | Self FRR / FAR |
| --- | --- | --- | --- |
| E clean | B3v3 | 30.00% / 0.00% | 10.00% / 0.00% |
| E ±8 | B3v3 | 51.00% / 0.00% | 69.00% / 0.00% |
| CF0 → CF21 | B3v3 | 0.00% / 2.20% | 0.00% / 0.00% |
| CF21 → OR21 | B3v3 | 0.00% / 0.55% | 0.00% / 0.55% |
| CF0 → OR21 | B3v3 | 0.00% / 0.00% | 0.00% / 0.00% |
| CF0 → CF21 | B6v6 | 0.00% / 0.00% | 0.00% / 0.00% |
| CF21 → OR21 | B6v6 | 7.14% / 0.00% | 0.00% / 0.55% |
| CF0 → OR21 | B6v6 | 7.14% / 0.00% | 0.00% / 0.00% |
<!-- /BENCH_TABLE_calibration -->

![(a) Study S3 10 探针题组在不同调用预算下的 EER（断轴放大低误差区），对比清洁单词 MMD-U 与清洁及 $\pm 8$ 抖动颜色指标；(b) 持出集 E 在未重调 B3v3 冻结阈值与置换检验下的同模型拒绝率（全部 8 柱 `FAR = 0.00%`）。](../figs/fig5_geometry_and_calibration.pdf)

### 5.4 多供应商推理栈与同家族稳健性（Study S2）

**多供应商权重核验与跨位宽不变性（Study S2）。** 研究 S2 对 6 个开放权重检查点分别锁定 3 家云提供商进行审计，横跨 12 家独立后端且零回退路由（共 18 个端点；补充材料 J）。面对异构推理引擎，多尺度 $D_{\mathrm{hyb}}$ 将 6v6 跨供应商 EER 从单尺度 $\tilde D_{\mathrm{E-reg}}$ 与 Color MMD-U 的 16.67% 压降至 5.93%（17/18 Top-1）。在 3v3 浅预算下，Color MMD-U EER 升至 19.78%，严格置换检验更误拒了 41.67% 的同权重跨主机配对。剥离 API 计费信封字段后，$D_{\mathrm{hyb}}$ 仍保持 5.93%（仅用纯内容语法为 5.56%，仅用颜色分量为 9.63%）。此外，同一权重在 `bf16/fp8` 与 `int4/fp4` 量化下的 RGB 调色板先验保持稳定。这一不变性有助于在不同精度托管商之间确认检查点身份，而排查同一权重的静默量化降级则需配合精度敏感探针。

**同家族档位替换与超参数稳健性。** 将 Dataset A（$8\times 6$）限定于 604 对同家族冒充对时，浅层 3v3 $\tilde D_{\mathrm{E-reg}}$ EER 从 5.36% 温和升至 10.10%。将采样预算提升至 Dataset B 的 $20\times 6$ 或 Study S3 的 $10\times 30$ 后，同家族 EER 降至 0.00%，冻结 $\mathrm{B}\rightarrow\mathrm{E}$ 同家族 FAR 亦为 0.00%（表 S7b）。上述表现不依赖精细调参：全部测试配置在 Dataset B 上均保持 0.00% EER；在持出集 Dataset E 上，$\tilde D_{\mathrm{E-reg}}$ 跨 $\delta_0 \in \{2,\ldots,50\}$ 的 EER 介于 0.00%–10.00%，单独扰动 $D_{\mathrm{hyb}}$ 各分量权重 $\pm 0.10$ 时介于 3.33%–4.44%（模型簇 Bootstrap 区间见补充材料 H）。

### 5.5 商用大模型目录前瞻性扩展验证（Study S6）

**面向 71 个未见模型的零样本泛化。** 在保持 10 套核心套件与 Dataset B 冻结阈值不变的前提下，研究 S6 评估了覆盖 189 个商用端点与 76 家上游提供商的 32,581 次前瞻性 OpenRouter 调用（图 6(b)；补充材料 N，表 S15–S17b）。在与 Datasets A–E 及 Studies S1–S5 零重叠的 71 个模型（32 个厂商家族）上，连续 $\tilde D_{\mathrm{E-reg}}$ 将浅层 3v3 EER 相对精确色号散度减半（4.63% 对 10.64%；0.9921 AUC）。未重调 `B3v3` 阈值在该队列上的表现与第 3.4 节推导的估计量权衡一致：高熵长尾模型推高了未中心化 V 能量的正例得分（48.03% FRR），而零 bootstrap 截断 U 能量将冻结 FRR 缩减逾六倍至 7.89%（注册自中心化达到 4.23% FRR 与 2.92% EER）。相应地，低方差的 $D_{\mathrm{hyb}}$（87.18%）与 $\tilde D_{\mathrm{E-reg}}$（83.38%）在 71 路 1:$N$ 模型库归因中领先。

**目录级隐蔽通过率与代理遥测。** 研究 S6 同时将研究 S4a 的隐式 CSS 与 JSON 金丝雀扩展至 187 个商用端点（11,262 次调用），取得 97.51% 的有效且未触发响应率（输出端未触发率达 99.99%；表 S16）。在 24,519 次四语种探针调用中，英文、中文、俄文与阿拉伯文的有效解析率均保持在 96.5% 以上。在 40 个单元全部有效的 107 个模型上（表 S17a），零样本跨语种匹配取得 0.8428–0.8911 AUC（19.61%–23.36% EER）；调色板先验虽跨文字体系延续，可靠核验仍需保持注册与巡检语种一致。此外，全目录遥测记录到 27.5% 的商用端点存在多提供商负载均衡，24.3% 的端点在传入禁思考参数后仍残留推理轨迹，因此生产审计约定须剥离推理前导文本并计量全部实付 Token。

![(a) Study S5 在 20 个锁定模型上的查询成本与同家族 EER 帕累托前沿（HuePrint 30c 含 10 划分均值与极值区间）；(b) Study S6 在 71 个零重叠未见模型上的 3v3 重扫 EER 与未重调 B3v3 冻结 FRR，附 189 端点目录遥测摘要。](../figs/fig6_competitor_and_scale.pdf)

---

## 6 服务监测与受控干预

### 6.1 响应复用与私有池随机子抽样

简单的响应重放在审计约定下易于约束：零熵筛查可直接捕获常数质心缓存重放，而将提示池保持私有（Dataset C 单套 64 次调用模板每模型总注册开销低于 $10{,}000$ 词元；补充材料 L）则可阻止静态查表重放历史直方图。为在长期巡检中降低单条提示暴露频次且不引入零样本改写漂移，监测器可一次性预注册多模板池，并在每次审计时随机抽取 $k$ 个匹配单元（表 S12b）。在 Dataset B 的 40 个单元中抽取 $k=10$ 个子样本可将单提示查询频次降低 $4$ 倍，同时将平均 EER 控制在 0.7% 以下。

在 Dataset B（$40\times 15$，采用全深度冻结 `B8v7` 阈值；表 S11）的受控数值连续性压力测试中，$\tilde D_{\mathrm{E-reg}}$ 在零冻结误拒与零冻结误受下吸收 $\pm 1$ 与 $\pm 8$ 通道抖动，同时可靠拦截强坐标畸变（包括 $\pm 15$ 抖动、全局 $\pm 8$ 通道偏置与步长 32 通道量化）。

### 6.2 结构化金丝雀与网关规则（Study S4）

网关过滤面临明显的不对称约束：简单正则可在 100% 的显式探针上捕获裸仅答指令（如 `"Reply with only..."`），但若直接封禁 `#RRGGBB` 字面量，则会误拦 65% 的正常前端 CSS 业务请求。研究 S4a（3,200 次调用；表 7）利用这一结构差异，将颜色选择嵌入单行 CSS 自定义属性与单字段 JSON 设计令牌，取得 99.75% 有效且未触发通过率（对照 LLMmap 8 道查询中 4 道触发规则）与 0.00% $\tilde D_{\mathrm{E-reg}}$ EER。裸探针注册向指令改写探针的跨格式比对（`S3a → S4b`）则将 EER 推高至 13.68%–15.00%，表明注册画像须与线上金丝雀语法保持一致。

**表 7：Study S4 网关输入/输出规则未触发率与隐式核验表现（20 正例 vs. 380 冒充对）**

<!-- RGB_TABLE_9 -->
| 探针及协议 | 输入未触发率 | 输出未触发率 | 有效且未触发 | $\tilde D_{\mathrm{E-reg}}$: Top-1 / AUC / EER | $D_{\mathrm{hyb}}$: Top-1 / AUC / EER |
| --- | --- | --- | --- | --- | --- |
| S3a (10 probes; 15v15) | 0.00% | 0.73% | 0.00% | 100.00% / 1.0000 / 0.00% | 100.00% / 0.9997 / 0.53% |
| S4a (5v5) | 100.00% | 99.97% | 99.75% (3192/3200) | 100.00% / 1.0000 / 0.00% | 100.00% / 0.9987 / 1.58% |
| S4b (3v3) | 0.00% | 2.50% | 0.00% | 100.00% / 0.9917 / 5.00% | 100.00% / 0.9683 / 8.95% |
| S3a → S4b (6v6) | — | — | — | 65.00% / 0.9154 / 15.00% | 85.00% / 0.9626 / 13.68% |
<!-- /RGB_TABLE_9 -->

**表注：** 有效且未触发要求解析有效且未触发任一端规则；`S3a → S4b (6v6)` 评估两者共有的 8 个英文单元。

### 6.3 混合路由与两阶段序贯筛查

**分层置换检验下的部分回退路由。** 当代理商按 $Q_\lambda = (1-\lambda)P + \lambda R$ 将比例 $\lambda$ 的请求分流至替代模型时，总体平方能量按 $\lambda^2 \mathcal{E}^2(P, R)$ 二次缩放，在低回退率下显著衰减距离信号（$\lambda = 0.2$；图 7）。针对整机替换标定的固定阈值（$\tau_{\mathrm{mid}}$）因此在小 $\lambda$ 下偏保守，而将未匹配的 $K=20$ 阈值直接套用于 $K=10$ 题组又会将清洁误拒率推高至 39.0%（图 7(b) 灰柱）。分层 999 次置换检验（$p \le 0.05$）无需冒充对调参即可直接对照同网关参考标定零分布分位数：在 Dataset B（$40\times 7$）上以零清洁误拒将 $\lambda=0.2$ 与 $\lambda=0.4$ 的检出率提升至 33.3% 与 91.4%，同时将 Study S3（$10\times 3$）的清洁 FRR 维持在 5% 名义水平附近（表 S12a）。在 Study S5 的 $\lambda=0.50$ 混合路由下，30 次调用 HuePrint 亦以低 $2.66$ 倍的查询支出在同家族降级检出上略胜 24 次调用 LLMmap（表 S13）。

**两阶段序贯筛查。** 为抑制高频巡检中的告警疲劳，我们对照 60 次调用参考，在 Dataset B 截断 U 阈值下回放 Study S3 每端点 5 个互不相交的 30 次调用第一阶段窗口（补充材料 L）。单靠第一阶段在 100 个正例窗口中产生 14 次初始越界；仅在越界后触发独立的 60 次调用第二阶段复核批次，即可将 100 个同标签窗口的误报从 14 个降至 1 个，同时捕获 97.9% 的同家族替换（186/190）。在正常履约工况下，该两阶段门控每次巡检平均需 $38.4 = 30 + 0.14\times 60$ 次期望调用（情景 G 下约 0.0087 USD）。

![二十个固定种子下的离线混合路由。(a) 单元匹配冻结阈值 $\tau_{\mathrm{mid}}$（实线）、未匹配 $K=20$ 迁移参考（灰点线）与分层 999 次置换检验（$p\le0.05$，虚线）的混合检出率；(b) $\lambda = 0$ 纯声明模型清洁误拒率（斜纹柱为置换检验 $p\le0.05$）。](../figs/fig7_mixed_routing.pdf)

### 6.4 运行开销

HuePrint 在业务流量带外以极低的 API 与本地计算开销运行（表 5、表 S10）。按 OpenRouter 公开目录费率 [30]，30 次第一阶段初筛成本低于 0.7 美分（八并发墙钟约 5.8 s），150 次完整审计中位成本为 3.45 美分，且在 20 个端点中的 19 个上低于 4.4 美分。唯一一例 0.27 USD 离群值出现在 `s3-deepseek-v3.2`，源于上游提供商 `GMICloud` 忽略禁思考参数，提示审计约定应同时监测计费词元异常与颜色距离。在单线程 CPU 上，纯 NumPy 能量评分单对仅需 0.08–0.31 ms（999 次置换检验低于 11 ms），而八查询多词元分类器 [16] 单条轨迹耗时达 4,701.9 ms。

---

## 7 局限性、部署准则与结论

### 7.1 局限性

黑盒行为审计核验端点相对注册参考画像的外部一致性，不等同于密码学硬件飞地证明 [5]。尽管实证语料已覆盖 189 个商用端点、76 家提供商与 21 天跨网关迁移，跨数月的生产级连续流式监测，以及在单一受控主机上解耦推理引擎与量化位宽的对照实验（补充研究 S2）仍是值得推进的后续工作。此外，尽管 CSS/JSON 金丝雀可规避静态指令过滤、私有池子采样可限制提示复用，配备学习式复杂度路由器的自适应代理商 [1], [2], [5] 仍可能将独立短探针导向声明检查点而对长上下文业务流量降级。这一边界普遍存在于各类带外主动监测方案 [4], [7], [16]，也是后续将设计令牌字段内联嵌入真实业务请求的原因。

### 7.2 部署准则

表 8 将四类常见 MaaS 监测场景映射至推荐的 HuePrint 统计量、标定规则与查询调度：满足 $n_c,m_c\ge 2$ 的同网关固定检查点 SLA 宜采用零 bootstrap 截断 U 能量配合两阶段复核；允许 $n_c=1$ 的稀疏预算适合注册 bootstrap 自中心化；跨主机异构开放权重栈推荐多尺度 $D_{\mathrm{hyb}}$；低比例部分回退路由则应启用同网关分层置换检验。跨全部四类场景，运行方均应在 $T=1.0$ 下结合零熵与亚中位延迟筛除缓存命中、通过与生产一致的系统提示封装完成注册、每次巡检从私有池随机抽取 $k$ 个匹配单元，并在获授权模型升级后刷新参考画像。

**表 8：代理式 MaaS 审计的运行统计量、标定规则与升级策略选择指南**

| 部署场景 | 首选统计量 | 阈值标定规则 | 在线调用调度 | 目标异常与适用边界 |
| --- | --- | --- | --- | --- |
| 同网关固定检查点 SLA（满足 $n_c, m_c \ge 2$） | 截断 U 能量比值 | 协议匹配冻结 $\tau_{\mathrm{mid}}$（零 bootstrap） | 30 次初筛 $\rightarrow$ 60 次二阶段复核 | 完整或同家族替换（期望 0.0087 USD G） |
| 稀疏或浅层采样单元（允许 $n_c = 1$） | 自中心化 $\Delta\tilde D_{\mathrm{E-reg}}$（$\alpha = 1$） | 256 次注册 $\mu_{\mathrm{self}}$ + 冻结 $\tau_{\mathrm{self}}$ | $20\times 3$（60 次）或 $k$-of-$M$ 子采样 | 跨多周封装漂移下的检查点替换 |
| 跨主机异构开放权重服务栈 | 多尺度混合量 $D_{\mathrm{hyb}}$ | 匹配队列冻结 $\tau_{\mathrm{mid}}$ | $20\times 6$（120 次）或 $16\times 5$ CSS/JSON | 跨供应商权重替换（容忍主机差异） |
| 分比例回退路由（$\lambda \in [0.2, 0.4]$） | 分层 Székely–Rizzo 能量检验 | 单元内 999 次标签置换（$p \le 0.05$） | $10\times 7$ 至 $40\times 7$（70–280 次） | 部分回退混合（仅限同网关参考） |

### 7.3 结论

无需模型权重、词元概率或服务商调度表，HuePrint 以低于 1 美分的期望初筛成本与不足 1 毫秒的本地 CPU 耗时实现了消费侧 SLA 行为一致性审计。在来自多达 189 个商用端点与 76 家提供商的 71,269 条云端响应中，结构化颜色探针在同家族核验上优于单词题组、开放集 LLMmap 与等成本长文本续写核，并避免了安全拒答与神经编码器开销。连续 RGB 几何、零 bootstrap U 比值、多尺度混合评分与两阶段复核相互配合，在跨网关、跨托管主机与 71 个未见模型上保持较高核验精度。未来工作将在跨多月真实流量中内联嵌入颜色令牌，并将两阶段级联接入自动化 SLA 升级流程。

## 致谢

Xiguan He 诚挚感谢父母与姐姐在日常生活中一直无微不至的关照与支持，直至今日。

依据 IEEE 出版规范，作者声明在研究过程中使用了 Gemini 4 Argon & Carbon 与 GPT-6 Astra 辅助重构部分 Python 离线分析与绘图脚本、LaTeX 排版以及第 1–7 节与补充材料的文字润色。全部实验设计、数学证明、云端 API 数据采集与实证结论均由作者独立制定并逐项核验，作者对全文内容的准确性与完整性承担全部责任。

---

## 参考文献

[1] L. Chen, M. Zaharia, and J. Zou, "FrugalGPT: How to use large language models while reducing cost and improving performance," *Trans. Mach. Learn. Res.*, Dec. 2024.

[2] I. Ong, A. Almahairi, V. Wu, W.-L. Chiang, T. Wu, J. E. Gonzalez, M. W. Kadous, and I. Stoica, "RouteLLM: Learning to route LLMs from preference data," in *Proc. 13th Int. Conf. Learning Representations (ICLR)*, 2025, pp. 34433–34448.

[3] O. Tibermacine and C. Tibermacine, "QoS-aware brokering for LLM-as-a-Service: SLA-constrained routing with drift detection," in *Proc. IEEE Int. Conf. Web Services (ICWS)*, 2026, pp. 925–933, doi: 10.1109/ICWS72778.2026.00112.

[4] I. Gao, P. Liang, and C. Guestrin, "Model equality testing: Which model is this API serving?" in *Proc. 13th Int. Conf. Learning Representations (ICLR)*, 2025, pp. 86369–86382.

[5] W. Cai, T. Shi, X. Zhao, and D. Song, "Are you getting what you pay for? Auditing model substitution in LLM APIs," Sep. 2025, arXiv:2504.04715.

[6] X. Zhu, Y. Ye, T. Qiu, H. Zhu, S. Tan, A. Mannan, J. Michala, R. A. Popa, and W. Neiswanger, "Auditing black-box LLM APIs with a rank-based uniformity test," in *Proc. 14th Int. Conf. Learning Representations (ICLR)*, 2026.

[7] T. Bruckner, "One token is enough: Fingerprinting and verifying large language models from single-token output distributions," Jul. 2026, arXiv:2607.10252.

[8] T. Zheng, J. Shao, J. Dai, S. Jiang, X. Chen, and C. Shen, "RESTLess: Enhancing state-of-the-art REST API fuzzing with LLMs in cloud service computing," *IEEE Trans. Services Comput.*, vol. 17, no. 6, pp. 4225–4238, Nov./Dec. 2024, doi: 10.1109/TSC.2024.3489441.

[9] H. Liu, X. Huang, M. Jia, T. Jia, J. Han, Z. Wu, and Y. Li, "UAC-AD: Unsupervised adversarial contrastive learning for anomaly detection on multi-modal data in microservice systems," *IEEE Trans. Services Comput.*, vol. 17, no. 6, pp. 3887–3900, Nov./Dec. 2024, doi: 10.1109/TSC.2024.3411481.

[10] L. Wang, J. Liu, and Q. He, "Concept drift-based checkpoint-restart for edge services rejuvenation," *IEEE Trans. Services Comput.*, vol. 16, no. 3, pp. 1713–1725, May/Jun. 2023, doi: 10.1109/TSC.2022.3210086.

[11] J. Kirchenbauer, J. Geiping, Y. Wen, J. Katz, I. Miers, and T. Goldstein, "A watermark for large language models," in *Proc. 40th Int. Conf. Machine Learning (ICML)*, vol. 202 of *PMLR*, 2023, pp. 17061–17084.

[12] J. Xu, F. Wang, M. D. Ma, P. W. Koh, C. Xiao, and M. Chen, "Instructional fingerprinting of large language models," in *Proc. Conf. North American Chapter Assoc. Computational Linguistics (NAACL-HLT)*, 2024, pp. 3277–3306.

[13] S. Shao, H. Zhu, Y. Li, H. Yao, T. Zhang, and Z. Qin, "FIT-Print: Toward false-claim-resistant model ownership verification via targeted fingerprint," *IEEE Trans. Inf. Forensics Security*, vol. 21, pp. 5612–5626, 2026, doi: 10.1109/TIFS.2026.3702542.

[14] A. Uchendu, T. Le, K. Shu, and D. Lee, "Authorship attribution for neural text generation," in *Proc. Conf. Empirical Methods in Natural Language Processing (EMNLP)*, 2020, pp. 8384–8395.

[15] M. Sun, Y. Yin, Z. Xu, J. Z. Kolter, and Z. Liu, "Idiosyncrasies in large language models," in *Proc. 42nd Int. Conf. Machine Learning (ICML)*, vol. 267 of *PMLR*, 2025, pp. 57854–57885.

[16] D. Pasquini, E. M. Kornaropoulos, and G. Ateniese, "LLMmap: Fingerprinting for large language models," in *Proc. 34th USENIX Security Symp. (USENIX Security 25)*, 2025, pp. 299–318.

[17] M. Gubri, D. Ulmer, H. Lee, S. Yun, and S. J. Oh, "TRAP: Targeted random adversarial prompt honeypot for black-box identification," in *Findings of the Assoc. Computational Linguistics: ACL 2024*, 2024, pp. 11496–11517.

[18] J. Leshin, M. Shah, I. Timmis, and D. Kang, "Behavioral fingerprints for LLM endpoint stability and identity," Mar. 2026, arXiv:2603.19022.

[19] T. Chauvin, C. Lalanne, E. Le Merrer, J.-M. Loubes, F. Taïani, and G. Tredan, "Token-efficient change detection in LLM APIs," in *Proc. 43rd Int. Conf. Machine Learning (ICML)*, vol. 306 of *PMLR*, 2026, pp. 13247–13277.

[20] A. K. Hopkins, A. Renda, and M. Carbin, "Can LLMs generate random numbers? Evaluating LLM sampling in controlled domains," in *ICML Workshop on Sampling and Optimization in Discrete Space (SODS)*, 2023.

[21] K. Van Koevering and J. Kleinberg, "Heads, tails, and AI fails: LLMs, randomness, and human judgments," Oct. 2026, arXiv:2406.00092.

[22] R. Bommasani, K. A. Creel, A. Kumar, D. Jurafsky, and P. Liang, "Picking on the same person: Does algorithmic monoculture lead to outcome homogenization?" in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 35, pp. 3663–3678, 2022.

[23] J. Kleinberg and M. Raghavan, "Algorithmic monoculture and social welfare," *Proc. Nat. Acad. Sci. USA*, vol. 118, no. 22, Art. no. e2018340118, Jun. 2021.

[24] D. Lei, K. Q. Lin, P. Lu, P. Torr, and J. Zou, "Thinking inertia: LLMs keep thinking when told not to," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2026.

[25] International Electrotechnical Commission, *Multimedia Systems and Equipment — Colour Measurement and Management — Part 2-1: Colour Management — Default RGB Colour Space — sRGB*, Standard IEC 61966-2-1:1999, 1999.

[26] J. Lin, "Divergence measures based on the Shannon entropy," *IEEE Trans. Inf. Theory*, vol. 37, no. 1, pp. 145–151, Jan. 1991.

[27] G. J. Székely and M. L. Rizzo, "Energy statistics: A class of statistics based on distances," *J. Stat. Plan. Inference*, vol. 143, no. 8, pp. 1249–1272, 2013.

[28] G. J. Székely and M. L. Rizzo, "Testing for equal distributions in high dimension," *InterStat*, no. 5, pp. 1–16, Nov. 2004.

[29] R. Bhatia, T. Jain, and Y. Lim, "On the Bures–Wasserstein distance between positive definite matrices," *Expositiones Math.*, vol. 37, no. 2, pp. 165–191, 2019.

[30] OpenRouter, "Models API: Public model catalog and pricing," https://openrouter.ai/api/v1/models, accessed Nov. 13 and Nov. 20, 2026; archived offline.

### 补充材料专用文献

[31] World Wide Web Consortium, *CSS Color Module Level 4*, Candidate Recommendation Draft, Nov. 3, 2026, sec. 19, "Sample code for color conversions," https://www.w3.org/TR/css-color-4/.

[32] International Commission on Illumination, "CIE 1976 L\*a\*b\* colour space," *International Lighting Vocabulary*, 2nd ed., CIE S 017:2020, entry 17-23-076, 2020.

[33] I. Csiszár, "Information-type measures of difference of probability distributions and indirect observations," *Studia Sci. Math. Hungar.*, vol. 2, pp. 299–318, 1967.

## 作者简介

**Xiguan He**，现于云南中医药大学信息学院（中国昆明）攻读医学信息工程工学学士学位，研究方向包括云服务保障、大语言模型评估、统计两样本检验与可信人工智能。

**Siqi Li**（通信作者，ORCID: `0009-0000-9194-7563`，邮箱：`lisiqi-vicky@foxmail.com`），信息科学博士，现为云南中医药大学信息学院（中国昆明）助理研究员，研究方向包括证据理论、知识工程、可信人工智能与医学人工智能。
