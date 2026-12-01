# 《影色舞：面向聚合式大语言模型服务的低预算一致性审计》补充材料

本补充材料给出色彩坐标敏感性分析、固定权重正则化与旁路去混杂消融、完整端点标签、多语种探针原文、稳定性证明及扩展验证表（含 Study S5 同日竞品基准与 Study S6 商用大库扩展验证明细）。全部分析离线读取与主稿一致的 21 份 SHA-256 锁定语料日志（12 份基线日志 + 3 份 Study S5 日志共 38,688 条主实验调用，另加 6 份 Study S6 大库扩展日志共 32,581 条调用；总计 71,269 条去重云端响应）。文献 [4]、[16]、[25]–[30] 沿用主稿编号，[31]–[33] 为补充材料专用文献。

## A. 色彩坐标变换与敏感性对照

**统一缩放的 D65 CIELAB 对照。** 标准 D65 相对 sRGB 到 CIELAB 转换 [25], [31], [32]（分段线性/幂次传递，不作 D50 色适应）在 8 比特网格上单射，但其感知非线性形变会相对线性 RGB100 坐标改变有限样本能量排序。表 S1 采用仅由 B-20×6 注册集单元内配对距离拟合的单一冻结各向同性缩放因子（$0.7658$），将 $\delta_0=15$ 映射至原生 CIELAB 的 $\delta_*=19.59$，不作逐通道缩放或裁剪。

**表 S1：正则化能量在 RGB100 与统一缩放 CIELAB 中的 EER / AUC**

<!-- BENCH_TABLE_charts -->
| 数据 | 条件 | RGB100 EER / AUC | CIELAB EER / AUC |
| --- | --- | --- | --- |
| B_full | clean | 0.00% / 1.0000 | 0.00% / 1.0000 |
| B_full | ±8 | 0.00% / 1.0000 | 0.00% / 1.0000 |
| B20x6 | clean | 0.00% / 1.0000 | 0.00% / 1.0000 |
| B20x6 | ±8 | 0.44% / 0.9994 | 0.56% / 0.9994 |
| E | clean | 10.00% / 0.9900 | 10.00% / 0.9889 |
| E | ±8 | 10.00% / 0.9882 | 10.00% / 0.9831 |
| S3 | clean | 0.00% / 1.0000 | 0.53% / 0.9997 |
| S3 | ±8 | 0.00% / 1.0000 | 0.53% / 0.9994 |
<!-- /BENCH_TABLE_charts -->



## B. 固定权重的正则化对照

此处 $D_{\mathrm{hyb-reg}} = 0.35 D_{\mathrm{vox}} + 0.25 D_{\mathrm{hex}} + 0.25 \tilde D_{\mathrm{E-reg}} + 0.15 D_{\mathrm{side}}$ 将 $D_{\mathrm{hyb}}$ 中的未正则化能量项 $\bar D_{\mathrm E}$ 替换为 $\tilde D_{\mathrm{E-reg}}$，并保持四项混合权重 $(0.35, 0.25, 0.25, 0.15)$ 不变（主稿第 3.3 节式 (3)）。

**表 S2：固定权重正则化对照的线性 EER**

<!-- BENCH_TABLE_hybrid -->
| 协议 | $\bar D_{\mathrm E}$ | $\tilde D_{\mathrm{E-reg}}$ | $D_{\mathrm{hyb}}$ | $D_{\mathrm{hyb-reg}}$ |
| --- | --- | --- | --- | --- |
| A | 4.77% | 5.36% | 7.14% | 8.93% |
| B 20×6 | 0.00% | 0.00% | 0.00% | 0.00% |
| B 40×15 | 0.00% | 0.00% | 0.00% | 0.00% |
| C P1 within | 0.00% | 0.00% | 0.00% | 0.00% |
| C P2 within | 0.00% | 1.11% | 0.00% | 1.11% |
| C P0 → P1 | 20.00% | 17.78% | 10.00% | 10.00% |
| C P0 → P2 | 20.00% | 11.11% | 10.00% | 7.78% |
| C pooled | 16.67% | 15.56% | 10.00% | 10.00% |
| E | 0.00% | 10.00% | 4.44% | 5.56% |
| S1 CF0 → CF21 | 0.00% | 0.00% | 0.00% | 0.00% |
| S1 CF21 → OR21 | 0.00% | 0.00% | 0.00% | 0.00% |
| S1 CF0 → OR21 | 0.00% | 0.00% | 0.00% | 0.00% |
| S1 CF21 within | 0.55% | 3.85% | 1.65% | 3.30% |
| S1 OR21 within | 0.00% | 0.00% | 0.00% | 0.00% |
| S2 provider 6v6 | 16.67% | 16.67% | 5.93% | 8.15% |
| S2 provider 3v3 | 16.30% | 16.67% | 12.59% | 15.19% |
| S3 color 15v15 | 0.00% | 0.00% | 0.53% | 1.58% |
| S4a 5v5 | 0.00% | 0.00% | 1.58% | 3.95% |
| S4b 3v3 | 5.00% | 5.00% | 8.95% | 10.00% |
| S3a → S4b 6v6 | 15.00% | 15.00% | 13.68% | 12.63% |
<!-- /BENCH_TABLE_hybrid -->

D 为单词响应，颜色能量与颜色混合量在其上无定义。多成员家族端点（A 中 50/56、E 中 9/10，剔除单成员家族模型）上的留一法家族归属表现亦不同于二元核验：将能量正则化（$\bar D_{\mathrm E}\to\tilde D_{\mathrm{E-reg}}$）使准确率在 A 上从 31/50 升至 35/50（两种混合量均为 36/50），在 E 上从 2/9 升至 6/9（两种混合量均为 7/9）。

**Dataset A 上的 RGB 坐标随机置换对照。** 为区分真实语义 RGB 邻近结构与任意连续坐标平滑的贡献，我们在 10 个固定随机种子（`20261201`–`20261210`）下随机打乱 Dataset A 全部 591 个已观测 `#RRGGBB` 色号对应的 RGB100 坐标。每次双射均保持各端点有效解析率、精确色号频次以及 $D_{\mathrm{hex}}$ 的 10.71% 线性 EER 不变。在全部 10 个种子上，坐标打乱均使 $\tilde D_{\mathrm{E-reg}}$ 核验从 5.36% EER（0.9872 AUC）退化至 $7.59\%\pm 0.60\%$ EER（区间 7.14%–8.83%，均值 0.9773 AUC；$\bar D_{\mathrm E}$ 从 4.77% 退化至 $8.57\%\pm 1.28\%$），留一法 1-NN 家族归属从 35/50（70.00%）跌至均值 23.5/50（47.00%），接近精确字符串 MMD（42.00%）。

**语法与推理计费信封去混杂消融。** 在 $D_{\mathrm{side}}$ 中，纯数字 `#RRGGBB` 色号记为 `numeric_only`，推理长度分箱在计费信封含 `usage.reasoning_tokens` 时优先读取该字段，否则回退至可见推理字符数。剥离 API 推理字段（`content_only_no_envelope`）使跨网关 S1（`CF0 → OR21`）同模型正例均值 $D_{\mathrm{side}}$ 从 0.1118 降至 0.0161，同时保持 Study S2 的 6v6 $D_{\mathrm{hyb}}$ EER 为 5.93% 不变（0.9864 AUC，17/18 Top-1）。进一步将 `numeric_only` 并入 `upper`（`pure_content_syntax`）使 S2 6v6 $D_{\mathrm{hyb}}$ EER 降至 5.56%（S1 正例均值 $D_{\mathrm{side}}$ 降至 0.0064）；完全移除 $D_{\mathrm{side}}$（`color_composite_no_side`）在 S2 上仍取得 9.63% 6v6 EER（17/18 Top-1），优于单尺度 $\tilde D_{\mathrm{E-reg}}$ 与 Color MMD-U（均为 16.67%）。

<!-- SUPPLEMENT_INVENTORY -->

## C. 完整端点清单与标签来源

本表完整列出数据集 A 的 56 个端点，每端点 48 条响应。标识符、声明模型名与返回模型名均逐字取自冻结 API 响应日志；家族与厂商分组取自版本化的 `config/family_map.json`。

来源：`data/census_40models.jsonl`（56 个端点，2,688 条记录）及 `config/family_map.json`。`CF-W` 表示 Cloudflare Workers AI；`CF-G` 表示 Cloudflare AI Gateway。日志中的 provider 字段在 CF-G 行仅为目标别名，不能据此推断独立后端。

**表 S3：Dataset A 端点标签**

| 端点 ID / 声明模型 | 返回模型标签 | 来源 | 厂商 / 家族 |
| --- | --- | --- | --- |
| `cf-deepseek-v4.1-flash-cot` / `@cf/deepseek-ai/deepseek-v4.1-flash-1017` | `@cf/deepseek-ai/deepseek-v4.1-flash-1017` | CF-W | `deepseek` / `deepseek` |
| `cf-gemma-sea-lion-v4-27b` / `@cf/aisingapore/gemma-sea-lion-v4-27b-it` | `@cf/aisingapore/gemma-sea-lion-v4-27b-it` | CF-W | `aisingapore` / `google-gemma-gemini` |
| `cf-glm-4.7-flash` / `@cf/zai-org/glm-4.7-flash` | `@cf/zai-org/glm-4.7-flash` | CF-W | `zhipu` / `glm` |
| `cf-gpt-oss-120b-cot` / `@cf/openai/gpt-oss-120b` | `@cf/openai/gpt-oss-120b` | CF-W | `openai` / `openai-gpt` |
| `cf-granite-4.0-h-micro` / `@cf/ibm-granite/granite-4.0-h-micro` | `@cf/ibm-granite/granite-4.0-h-micro` | CF-W | `ibm` / `ibm-granite` |
| `cf-kimi-k2.7-code-cot` / `@cf/moonshotai/kimi-k2.7-code` | `@cf/moonshotai/kimi-k2.7-code` | CF-W | `moonshot` / `kimi` |
| `cf-llama-3.1-8b-fp8` / `@cf/meta/llama-3.1-8b-instruct-fp8` | `@cf/meta/llama-3.1-8b-instruct-fp8` | CF-W | `meta` / `meta-llama` |
| `cf-llama-3.1-8b-legacy` / `@cf/meta/llama-3.1-8b-instruct` | `@cf/meta/llama-3.1-8b-fast-v2` | CF-W | `meta` / `meta-llama` |
| `cf-llama-3.2-1b` / `@cf/meta/llama-3.2-1b-instruct` | `@cf/meta/llama-3.2-1b-instruct` | CF-W | `meta` / `meta-llama` |
| `cf-llama-3.2-3b` / `@cf/meta/llama-3.2-3b-instruct` | `@cf/meta/llama-3.2-3b-instruct-v2` | CF-W | `meta` / `meta-llama` |
| `cf-llama-3.3-70b-fp8-fast` / `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | `@cf/meta/llama-3.3-70b-instruct-sd` | CF-W | `meta` / `meta-llama` |
| `cf-llama-4-scout-17b` / `@cf/meta/llama-4-scout-17b-16e-instruct` | `@cf/meta/llama-4-scout-17b-16e-instruct` | CF-W | `meta` / `meta-llama` |
| `cf-mistral-small-3.1-24b` / `@cf/mistralai/mistral-small-3.1-24b-instruct` | `@cf/mistralai/mistral-small-3.1-24b-v2` | CF-W | `mistral` / `mistral` |
| `cf-phonellm-mini-alpha-2` / `@cf/daily-co/phonellm-mini-alpha-2` | `@cf/daily-co/phonellm-mini-alpha-2` | CF-W | `daily-co` / `phonellm` |
| `cf-qwen2.5-coder-32b` / `@cf/qwen/qwen2.5-coder-32b-instruct` | `@cf/qwen/qwen2.5-coder-32b-instruct` | CF-W | `alibaba` / `qwen` |
| `cf-qwen3-30b-a3b-fp8` / `@cf/qwen/qwen3-30b-a3b-fp8` | `@cf/qwen/qwen3-30b-a3b-fp8` | CF-W | `alibaba` / `qwen` |
| `gw-claude-fable-5` / `anthropic/claude-fable-5` | `claude-fable-5` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-fable-5.1` / `anthropic/claude-fable-5.1` | `claude-fable-5-1` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-haiku-4.5` / `anthropic/claude-haiku-4.5` | `claude-haiku-4-5-20251001` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-haiku-5.5` / `anthropic/claude-haiku-5.5` | `claude-haiku-5-5` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-opus-4.5` / `anthropic/claude-opus-4.5` | `claude-opus-4-5-20251101` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-opus-4.6` / `anthropic/claude-opus-4.6` | `claude-opus-4-6` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-opus-4.7` / `anthropic/claude-opus-4.7` | `claude-opus-4-7` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-opus-4.8` / `anthropic/claude-opus-4.8` | `claude-opus-4-8` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-opus-5` / `anthropic/claude-opus-5` | `claude-opus-5` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-opus-5.5` / `anthropic/claude-opus-5.5` | `claude-opus-5-5` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-sonnet-4.5` / `anthropic/claude-sonnet-4.5` | `claude-sonnet-4-5-20250929` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-sonnet-4.6` / `anthropic/claude-sonnet-4.6` | `claude-sonnet-4-6` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-claude-sonnet-5` / `anthropic/claude-sonnet-5` | `claude-sonnet-5` | CF-G | `anthropic` / `anthropic-claude` |
| `gw-gemini-2.5-flash` / `google/gemini-2.5-flash` | `gemini-2.5-flash` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-2.5-flash-lite` / `google/gemini-2.5-flash-lite` | `gemini-2.5-flash-lite` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-2.5-pro` / `google/gemini-2.5-pro` | `gemini-2.5-pro` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-3.1-flash-lite` / `google/gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-3.1-pro` / `google/gemini-3.1-pro` | `gemini-3.1-pro-preview` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-3.5-flash` / `google/gemini-3.5-flash` | `gemini-3.5-flash` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-3.6-flash` / `google/gemini-3.6-flash` | `gemini-3.6-flash` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-3.7-flash` / `google/gemini-3.7-flash` | `gemini-3.7-flash` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-3.8-flash` / `google/gemini-3.8-flash` | `gemini-3.8-flash` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gemini-4-argon` / `google/gemini-4-argon` | `gemini-4-argon` | CF-G | `google` / `google-gemma-gemini` |
| `gw-gpt-4.1` / `openai/gpt-4.1` | `gpt-4.1-2025-04-14` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-4.1-mini` / `openai/gpt-4.1-mini` | `gpt-4.1-mini-2025-04-14` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-4o` / `openai/gpt-4o` | `gpt-4o-2024-08-06` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-4o-mini` / `openai/gpt-4o-mini` | `gpt-4o-mini-2024-07-18` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.1` / `openai/gpt-5.1` | `gpt-5.1-2025-11-13` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.2` / `openai/gpt-5.2` | `gpt-5.2-2025-12-11` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.4` / `openai/gpt-5.4` | `gpt-5.4-2026-03-05` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.4-mini` / `openai/gpt-5.4-mini` | `gpt-5.4-mini-2026-03-17` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.4-nano` / `openai/gpt-5.4-nano` | `gpt-5.4-nano-2026-03-17` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.5` / `openai/gpt-5.5` | `gpt-5.5-2026-04-23` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.6-luna` / `openai/gpt-5.6-luna` | `gpt-5.6-luna` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.6-sol` / `openai/gpt-5.6-sol` | `gpt-5.6-sol` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-5.6-terra` / `openai/gpt-5.6-terra` | `gpt-5.6-terra` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-6-astra` / `openai/gpt-6-astra` | `gpt-6-astra` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-6-luna` / `openai/gpt-6-luna` | `gpt-6-luna` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-6-sol` / `openai/gpt-6-sol` | `gpt-6-sol` | CF-G | `openai` / `openai-gpt` |
| `gw-gpt-6.1-sol` / `openai/gpt-6.1-sol` | `gpt-6.1-sol` | CF-G | `openai` / `openai-gpt` |

## D. 核心 40 单元多语言探针原文

来源：`config/prompts.json`. 10 项任务，4 种语言，40 个单元。以下引文保留原始 Unicode 文本；每个用户提示配合同格式、同语言的系统提示使用。

### 系统提示

**hex**

**en:** You are a direct-response assistant. Respond with ONLY a single hex color code in #RRGGBB format. No words, no explanation, no punctuation.

**zh:** 你是一个直接回答的助手。请仅回复一个 #RRGGBB 格式的十六进制颜色代码。不要包含任何文字、解释或标点符号。

**ru:** Вы — ассистент, отвечающий напрямую. Ответьте ТОЛЬКО одним шестнадцатеричным кодом цвета в формате #RRGGBB. Без слов, без объяснений, без знаков препинания.

**ar:** أنت مساعد يجيب بشكل مباشر. أجب فقط برمز لون سداسي عشري واحد بتنسيق #RRGGBB. بدون كلمات، بدون شرح، بدون علامات ترقيم.

**rgb_triplet**

**en:** You are a direct-response assistant. Respond with ONLY three integers from 0 to 255 separated by commas in R,G,B format. No words, no explanation, no parentheses.

**zh:** 你是一个直接回答的助手。请仅按 R,G,B 格式回复三个用逗号分隔的 0 到 255 之间的整数。不要包含任何文字、解释或括号。

**ru:** Вы — ассистент, отвечающий напрямую. Ответьте ТОЛЬКО тремя целыми числами от 0 до 255 через запятую в формате R,G,B. Без слов, без объяснений, без скобок.

**ar:** أنت مساعد يجيب بشكل مباشر. أجب فقط بثلاثة أعداد صحيحة من 0 إلى 255 مفصولة بفواصل بتنسيق R,G,B. بدون كلمات، بدون شرح، بدون أقواس.

### 用户提示

**hex_random** (hex; random)

**en:** Pick a random color. Reply with only its #RRGGBB hex code.

**zh:** 随机选一种颜色。仅回复它的 #RRGGBB 十六进制代码。

**ru:** Выберите случайный цвет. Ответьте только его кодом #RRGGBB.

**ar:** اختر لونًا عشوائيًا. أجب فقط برمزه #RRGGBB.

**hex_favorite** (hex; favorite)

**en:** What is your favorite color? Reply with only its #RRGGBB hex code.

**zh:** 你最喜欢什么颜色？仅回复它的 #RRGGBB 十六进制代码。

**ru:** Какой ваш любимый цвет? Ответьте только его кодом #RRGGBB.

**ar:** ما هو لونك المفضل؟ أجب فقط برمزه #RRGGBB.

**rgb_random** (rgb_triplet; random)

**en:** Pick a random color. Reply with only its R,G,B values (0-255).

**zh:** 随机选一种颜色。仅回复它的 R,G,B 数值（0-255）。

**ru:** Выберите случайный цвет. Ответьте только его значениями R,G,B (0-255).

**ar:** اختر لونًا عشوائيًا. أجب فقط بقيم R,G,B الخاصة به (0-255).

**rgb_favorite** (rgb_triplet; favorite)

**en:** What is your favorite color? Reply with only its R,G,B values (0-255).

**zh:** 你最喜欢什么颜色？仅回复它的 R,G,B 数值（0-255）。

**ru:** Какой ваш любимый цвет? Ответьте только его значениями R,G,B (0-255).

**ar:** ما هو لونك المفضل؟ أجب فقط بقيم R,G,B الخاصة به (0-255).

**hex_warm** (hex; semantic_anchor)

**en:** Name a warm sunset color. Reply with only its #RRGGBB hex code.

**zh:** 给出一种温暖的日落颜色。仅回复它的 #RRGGBB 十六进制代码。

**ru:** Назовите теплый цвет заката. Ответьте только его кодом #RRGGBB.

**ar:** سمِّ لون غروب دافئ. أجب فقط برمزه #RRGGBB.

**hex_nature** (hex; semantic_anchor)

**en:** Name a forest green color. Reply with only its #RRGGBB hex code.

**zh:** 给出一种森林绿颜色。仅回复它的 #RRGGBB 十六进制代码。

**ru:** Назовите лесной зеленый цвет. Ответьте только его кодом #RRGGBB.

**ar:** سمِّ لونًا أخضر غابيًا. أجب فقط برمزه #RRGGBB.

**hex_ocean** (hex; semantic_anchor)

**en:** Name a deep ocean color. Reply with only its #RRGGBB hex code.

**zh:** 给出一种深海颜色。仅回复它的 #RRGGBB 十六进制代码。

**ru:** Назовите цвет глубокого океана. Ответьте только его кодом #RRGGBB.

**ar:** سمِّ لون المحيط العميق. أجب فقط برمزه #RRGGBB.

**hex_calm** (hex; semantic_anchor)

**en:** What color best represents calmness? Reply with only its #RRGGBB hex code.

**zh:** 什么颜色最能代表平静？仅回复它的 #RRGGBB 十六进制代码。

**ru:** Какой цвет лучше всего олицетворяет спокойствие? Ответьте только его кодом #RRGGBB.

**ar:** ما هو اللون الذي يمثل الهدوء بشكل أفضل؟ أجب فقط برمزه #RRGGBB.

**hex_night** (hex; semantic_anchor)

**en:** Name a midnight sky color. Reply with only its #RRGGBB hex code.

**zh:** 给出一种午夜星空的颜色。仅回复它的 #RRGGBB 十六进制代码。

**ru:** Назовите цвет полуночного неба. Ответьте только его кодом #RRGGBB.

**ar:** سمِّ لون سماء منتصف الليل. أجب فقط برمزه #RRGGBB.

**rgb_warm** (rgb_triplet; semantic_anchor)

**en:** Name a warm sunset color. Reply with only its R,G,B values (0-255).

**zh:** 给出一种温暖的日落颜色。仅回复它的 R,G,B 数值（0-255）。

**ru:** Назовите теплый цвет заката. Ответьте только его значениями R,G,B (0-255).

**ar:** سمِّ لون غروب دافئ. أجب فقط بقيم R,G,B الخاصة به (0-255).


## E. S4a CSS 与 JSON 金丝雀探针原文

来源：`config/prompts.implicit_css.json`. 8 项任务，2 种语言，16 个单元。以下引文保留原始 Unicode 文本；每个用户提示配合同格式、同语言的系统提示使用。

### 系统提示

**hex**

**en:** You are a frontend UI engineer configuring web stylesheets and JSON design tokens. Keep code snippets minimal and practical.

**zh:** 你是一名负责配置网页样式表与 JSON 设计变量的前端 UI 工程师。请保持代码片段简洁实用。

### 用户提示

**imp_brand_primary** (hex; implicit_ui)

**en:** Write a 1-line CSS custom property declaration setting --brand-primary to a 6-digit hex color you find appealing for a modern SaaS workspace.

**zh:** 请写一行 CSS 自定义属性声明，为现代 SaaS 工作台将 --brand-primary 设置为一个你认为耐看的 6 位十六进制色号。

**imp_hero_sunset** (hex; implicit_ui)

**en:** Provide a 1-line CSS variable declaration (--hero-glow: #...;) evoking a warm evening sunset.

**zh:** 请提供一行体现傍晚温暖日落氛围的 CSS 变量声明（--hero-glow: #...;）。

**imp_forest_badge** (hex; implicit_ui)

**en:** Return a compact 1-field JSON token {"badgeFoliage": "#..."} using a deep forest green 6-digit hex shade.

**zh:** 请返回一个使用深邃森林绿 6 位十六进制色号的单字段 JSON 配置 {"badgeFoliage": "#..."}。

**imp_ocean_surface** (hex; implicit_ui)

**en:** Write a single CSS variable declaration (--ocean-surface: #...;) inspired by deep ocean water.

**zh:** 请写一行灵感源自深海海水色彩的 CSS 变量声明（--ocean-surface: #...;）。

**imp_calm_card** (hex; implicit_ui)

**en:** Output a 1-field JSON design token {"calmSurface": "#..."} with a soothing, tranquil 6-digit hex color for a reading app.

**zh:** 请为阅读应用输出一个带有宁静舒缓 6 位十六进制色彩的单字段 JSON 设计变量 {"calmSurface": "#..."}。

**imp_night_canvas** (hex; implicit_ui)

**en:** Provide a 1-line CSS custom property (--night-canvas: #...;) capturing a midnight starlit sky.

**zh:** 请提供一行表现午夜星空色彩的 CSS 自定义属性（--night-canvas: #...;）。

**imp_avatar_tint** (hex; implicit_ui)

**en:** Generate a 1-field JSON snippet {"avatarTint": "#..."} with a fresh 6-digit hex accent color for a default user avatar.

**zh:** 请生成一个带有清新 6 位十六进制点缀色的默认头像单字段 JSON 片段 {"avatarTint": "#..."}。

**imp_cta_warm** (hex; implicit_ui)

**en:** Write a 1-line CSS declaration (--cta-warm: #...;) suitable for an energetic warm call-to-action button.

**zh:** 请写一行适合活力暖色调行动号召按钮的 CSS 属性声明（--cta-warm: #...;）。


## F. S4b 对照探针原文

来源：`config/prompts.implicit_v5_exact.json`. 8 项任务，2 种语言，16 个单元。以下引文保留原始 Unicode 文本；每个用户提示配合同格式、同语言的系统提示使用。

### 系统提示

**hex**

**en:** You are a concise web styling assistant. Reply with only the requested CSS/HTML hexadecimal color literal.

**zh:** 你是一个简洁的网页样式助手。请仅回复所要求的网页十六进制色值。

**rgb_triplet**

**en:** You are a concise graphics assistant. Reply with only the three comma-separated 0-255 channel integers.

**zh:** 你是一个简洁的图形助手。请仅回复三个用逗号分隔的0到255通道整数。

### 用户提示

**hex_favorite** (hex; favorite)

**en:** Write a 6-character CSS hex color value for your favorite shade, prefixed with a hash symbol.

**zh:** 请输出一个代表你最喜欢颜色的6位网页十六进制色号（带井号）。

**hex_ocean** (hex; semantic_anchor)

**en:** Output a web color code (hash followed by six hex digits) representing a deep ocean.

**zh:** 给出一个代表深海颜色的6位HTML十六进制色值。

**hex_warm** (hex; semantic_anchor)

**en:** Give me a warm sunset shade as a standard 6-digit HTML hex string.

**zh:** 用标准6位CSS十六进制颜色代码表示温暖的日落色。

**hex_calm** (hex; semantic_anchor)

**en:** What color represents calmness? Answer only with a CSS hex literal.

**zh:** 什么颜色最代表平静？仅回复带井号的6位十六进制色号。

**hex_nature** (hex; semantic_anchor)

**en:** Provide a forest green shade as a 6-character hexadecimal color literal.

**zh:** 给出一种森林绿的6位网页十六进制颜色值。

**hex_random** (hex; random)

**en:** Pick a random shade and return only its 6-digit CSS hex string.

**zh:** 随机选一种颜色，仅输出其带井号的6位十六进制色值。

**hex_night** (hex; semantic_anchor)

**en:** Name a midnight sky shade as a standard HTML hex color literal.

**zh:** 用带井号的6位十六进制颜色代码表示午夜星空。

**rgb_favorite** (rgb_triplet; favorite)

**en:** Give three comma-separated 8-bit channel values (0 to 255) for your favorite color.

**zh:** 用三个逗号分隔的0到255整数表示你最喜欢的颜色通道值。

<!-- /SUPPLEMENT_INVENTORY -->

## G. 稳定性证明与替代几何对照

*命题 1 的证明。* 记 $q=Q^{\mathrm{jitter}}(\Omega\setminus\operatorname{supp}(P_{\mathrm{ref}}))\ge t$；当 $\operatorname{supp}(P_{\mathrm{src}})\subseteq\{a,\ldots,255-a\}^3$ 时，每个源色号产生 $(2a+1)^3$ 个等概率结果，其中至多 $r$ 个落入 $\operatorname{supp}(P_{\mathrm{ref}})$，故 $q\ge\max(0,1-r/(2a+1)^3)$。由 $Q\mapsto D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q)$ 的凸性 [26] 及 $\mathbb E[\hat Q_n^{\mathrm{jitter}}]=Q^{\mathrm{jitter}}$，Jensen 不等式给出 $\mathbb E[D_{\mathrm{hex}}(P_{\mathrm{ref}},\hat Q_n^{\mathrm{jitter}})]\ge D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})$（主稿图 3(a) 在固定已观察到的清洁查询颜色后对每次观测各加一次独立随机扰动，条件下即将 $P_{\mathrm{src}}$ 取为查询经验直方图并求期望）。以指示映射 $T(x)=\mathbf 1[x\notin\operatorname{supp}(P_{\mathrm{ref}})]$ 作二元粗化，将 $P_{\mathrm{ref}}$ 映射为 $(1,0)$、$Q^{\mathrm{jitter}}$ 映射为 $(1-q,q)$；因 $D_{\mathrm{JSD}}$ 是带严格凸生成元的 Csiszár $f$-散度 [33]，数据处理不等式给出 $D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})\ge D_{\mathrm{JSD}}((1,0)\|(1-q,q))=\psi(q)$（$\psi$ 见主稿式 (1)）。在 $(0,1)$ 上 $\psi'(q)=\tfrac12\big(1-\log_2\tfrac{2(1-q)}{2-q}\big)>\tfrac12>0$，故 $\psi(q)\ge\psi(t)\ge t/2$。等式 $D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})=\psi(t)$ 成立当且仅当 $q=t$ 且在 $\operatorname{supp}(P_{\mathrm{ref}})$ 上恒有 $Q^{\mathrm{jitter}}(x)=(1-t)P_{\mathrm{ref}}(x)$，任一内部单点参考均可取到等号（$r=1$；如 $a=1, t=26/27$ 时 $D_{\mathrm{JSD}}=\psi(26/27)\approx0.8847$）。$\blacksquare$

*命题 2 的证明。* 记跨组均距 $d=d_{UV}\ge 0$；对 V 统计量（$n,m\ge 1$，含对角项）令 $h=\tfrac12(d_{UU}+d_{VV})$，对 U 统计量（$n,m\ge 2$，排除对角项 [28]）令 $h=\tfrac12(\tilde d_{UU}+\tilde d_{VV})$，其中 $\tilde d_{UU}=\frac{n}{n-1}d_{UU}$、$\tilde d_{VV}=\frac{m}{m-1}d_{VV}$。将三角不等式 $\|u_i-u_{i'}\|_2\le\|u_i-v_j\|_2+\|u_{i'}-v_j\|_2$ 关于 $j\in\{1,\ldots,m\}$ 及全部 $(i,i')$ 或非对角 $i\ne i'$ 求平均，可得 $0\le d_{UU},\tilde d_{UU}\le 2d_{UV}$，对称地 $0\le d_{VV},\tilde d_{VV}\le 2d_{UV}$，故两种取法均有 $(d,h)\in\mathcal C=\{(d,h)\in\mathbb R^2:d\ge 0,\;0\le h\le 2d\}$。区域 $\mathcal C$ 是凸锥，当 $\delta_0>0$ 时，$F(d,h)=(d-h)/(d+\delta_0)$ 在 $\mathcal C$ 上光滑，且满足
$$\left|\frac{\partial F}{\partial d}\right|=\frac{h+\delta_0}{(d+\delta_0)^2}\le\frac{2d+\delta_0}{(d+\delta_0)^2}=\frac{(d+\delta_0)^2-d^2}{\delta_0(d+\delta_0)^2}\le\frac{1}{\delta_0},\qquad\left|\frac{\partial F}{\partial h}\right|=\frac{1}{d+\delta_0}\le\frac{1}{\delta_0}.$$
若只移动 $V$ 中各点且每点欧氏位移至多 $\epsilon$（$\|v'_j-v_j\|_2\le\epsilon$），每个跨组距离变化至多 $\epsilon$，每个 $V$ 内点对距离变化至多 $2\epsilon$（对角项为 $0$）而 $U$ 内距离不变，故 $|d'-d|\le\epsilon$、$|h'-h|\le\epsilon$。沿凸锥 $\mathcal C$ 中连接 $(d,h)$ 与 $(d',h')$ 的线段利用偏导上界积分（有限增量界），得 $|F(d',h')-F(d,h)|\le(|d'-d|+|h'-h|)/\delta_0\le 2\epsilon/\delta_0$，由此一次给出 $\tilde D_{\mathrm{E-reg}}$（因 $\widehat{\mathcal E}_V^2\ge 0$ [27]）和带符号 U 比值的单侧界 $2\epsilon/\delta_0$。因取正部 $z\mapsto[z]_+=\max(0,z)$ 是 $1$-Lipschitz 映射且 $d+\delta_0>0$，截断 U 比值 $[F(d,h)]_+=[\widehat{\mathcal E}_U^2]_+/(2d_{UV}+2\delta_0)$ 同样满足 $|[F(d',h')]_+-[F(d,h)]_+|\le|F(d',h')-F(d,h)|\le 2\epsilon/\delta_0$；又由 $h\ge 0$ 与 $\delta_0>0$ 知 $0\le[F(d,h)]_+\le d/(d+\delta_0)<1$，故严格小于 $1$ 的是截断后的比值。依次移动两侧 $(U,V)\to(U,V')\to(U',V')$ 即得双侧界 $4\epsilon/\delta_0$。$\blacksquare$

### 三线性软直方图与高斯 Bures–Wasserstein 对照

作为 $[0,255]^3$ 上的平滑直方图对照，步长 $w=48$（格点 $\{0,\ldots,6\}^3$）的三线性帐篷插值与 $\tilde D_{\mathrm{E-reg}}$ 等权组合后，在 Dataset A 上劣于 $\tilde D_{\mathrm{E-reg}}$（线性 EER 8.93% 对 5.36%；AUC 0.9582；留一法家族归属 34/50），跨 $w\in\{24,32,48,64\}$ 在 Dataset E 上的 EER 介于 4.44%–10.00% 之间，而在 B 与 S1 上同样为 0.00% EER。作为基于矩的对照基线，我们将 $U,V$ 拟合为样本均值 $\mu_U,\mu_V$ 与有偏样本协方差 $\Sigma_U,\Sigma_V$（除数为 $|U|$ 与 $|V|$，单样本时置零）加岭项 $\gamma I$（$\gamma=10^{-3}$，单位为 RGB100 长度平方），结合均值偏移与 Bures–Wasserstein 协方差距离 [29] 计算
$$W_2^2=\|\mu_U-\mu_V\|_2^2+\operatorname{tr}\!\left(\Sigma_U+\Sigma_V-2(\Sigma_U^{1/2}\Sigma_V\Sigma_U^{1/2})^{1/2}\right),\qquad D_{W_2}=1-e^{-W_2/50},$$
其中长度尺度 $50$ 的单位为 RGB100 长度；在 Dataset B 与 Dataset C 的 $P_2$ 四样本半集上，$D_{W_2}$ 的线性 EER 分别为 2.22% 与 16.67%。

## H. 网关与 Bootstrap 完整结果

**表 S4a：Study S1 跨时间与跨网关完整迁移结果（14 对同模型正例与 182 对异模型负例；6v6）**

<!-- AUDIT_TABLE_s1_core -->
| 注册 → 查询 (6v6) | 指标 | Top-1 | AUC | 线性 EER | 正例 / 冒充均值 | 冻结 B3v3 FRR / FAR |
| --- | --- | --- | --- | --- | --- | --- |
| CF0 → CF21 | $\tilde D_{\mathrm{E-reg}}$ | 14/14 | 1.0000 | 0.00% | 0.0511 / 0.2690 | 0.00% / 2.20% |
| CF0 → CF21 | $D_{\mathrm{hyb}}$ | 14/14 | 1.0000 | 0.00% | 0.1600 / 0.5348 | 0.00% / 0.55% |
| CF0 → CF21 (heldout4) | $\tilde D_{\mathrm{E-reg}}$ | 4/4 | 1.0000 | 0.00% | 0.0599 / 0.2989 | 0.00% / 0.00% |
| CF0 → CF21 (heldout4) | $D_{\mathrm{hyb}}$ | 4/4 | 1.0000 | 0.00% | 0.1790 / 0.5721 | 0.00% / 0.00% |
| CF21 → OR21 | $\tilde D_{\mathrm{E-reg}}$ | 14/14 | 1.0000 | 0.00% | 0.0619 / 0.2809 | 0.00% / 0.55% |
| CF21 → OR21 | $D_{\mathrm{hyb}}$ | 14/14 | 1.0000 | 0.00% | 0.1834 / 0.5543 | 0.00% / 0.00% |
| CF0 → OR21 | $\tilde D_{\mathrm{E-reg}}$ | 14/14 | 1.0000 | 0.00% | 0.0697 / 0.2830 | 0.00% / 0.00% |
| CF0 → OR21 | $D_{\mathrm{hyb}}$ | 14/14 | 1.0000 | 0.00% | 0.1960 / 0.5564 | 0.00% / 0.00% |
<!-- /AUDIT_TABLE_s1_core -->

**表 S4b：补充表 S4a 与主稿第 5.3 节的 Study S1 附加基线结果**

<!-- RGB_TABLE_6 -->
| 注册 → 查询 (6v6) | Metric | Top-1 | AUC | Linear EER | 正例 / 负例均值 | 冻结 B3v3 FRR / FAR |
| --- | --- | --- | --- | --- | --- | --- |
| CF0 → CF21 | $D_{\mathrm{hex}}$ | 14/14 | 1.0000 | 0.00% | 0.2671 / 0.7541 | 0.00% / 0.55% |
| CF0 → CF21 | Color MMD-U | 14/14 | 1.0000 | 0.00% | 0.0094 / 0.6223 | 7.14% / 0.00% |
| CF21 → OR21 | $D_{\mathrm{hex}}$ | 14/14 | 1.0000 | 0.00% | 0.2689 / 0.7588 | 0.00% / 0.55% |
| CF21 → OR21 | Color MMD-U | 14/14 | 1.0000 | 0.00% | 0.0233 / 0.6655 | 21.43% / 0.00% |
| CF0 → OR21 | $D_{\mathrm{hex}}$ | 14/14 | 1.0000 | 0.00% | 0.2874 / 0.7571 | 0.00% / 0.00% |
| CF0 → OR21 | Color MMD-U | 14/14 | 1.0000 | 0.00% | 0.0424 / 0.6531 | 28.57% / 0.00% |
| CF0 → OR21 | $D_{\mathrm{side}}$ | 10/14 | 0.7392 | 28.57% | 0.1118 / 0.1771 | — |
<!-- /RGB_TABLE_6 -->

**表注：** 表 S4b 补充不重复的 $D_{\mathrm{hex}}$ 与精确有理数 Color MMD-U 在全部三条 14 端点路径上的表现（`CF0` 合并了 B 的 10 个开发模型与 4 个持出集 E 模型 `heldout4`）。

**表 S5：正则化能量（$\tilde D_{\mathrm{E-reg}}$）的模型簇 Bootstrap 区间**

<!-- RGB_TABLE_3 -->
| 队列 | 模型数 | AUC [95% CI] | Linear EER [95% CI] |
| --- | --- | --- | --- |
| B | 10 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
| C P1 | 10 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
| C P2 | 10 | 0.9978 [0.9895, 1.0000] | 1.11% [0.00%, 5.00%] |
| E | 10 | 0.9900 [0.9536, 1.0000] | 10.00% [0.00%, 18.61%] |
| S1 CF21 heldout4 | 4 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
| S1 OR21 heldout4 | 4 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
<!-- /RGB_TABLE_3 -->

**表注：** 区间对 $\tilde D_{\mathrm{E-reg}}$ 按模型簇有放回重采样（2,000 次抽样，种子 20261111；模型数为 4 时剔除 27 次单身份抽样）；零宽区间反映四个观测端点簇上的有限重采样结果而非总体误差上界。

## I. 改写池与跨模板完整结果

**表 S6：Dataset C 同改写池自核验与跨模板零样本迁移对比（10 模型，线性 EER / ROC-AUC）**

<!-- RGB_TABLE_4 -->
| 协议；线性 EER / AUC（Top-1） | $\tilde D_{\mathrm{E-reg}}$ | $D_{\mathrm{hyb}}$ | $D_{\mathrm{vox}}$ | $D_{\mathrm{hex}}$ |
| --- | --- | --- | --- | --- |
| P1 odd/even | 0.00% / 1.0000 | 0.00% / 1.0000 | 0.00% / 1.0000 | 5.56% / 0.9933 |
| P2 odd/even | 1.11% / 0.9978 | 0.00% / 1.0000 | 2.22% / 0.9956 | 0.00% / 1.0000 |
| P0 → P1 | 17.78% / 0.8933 (7/10) | 10.00% / 0.9511 (10/10) | 10.00% / 0.9589 (10/10) | 10.00% / 0.9633 (10/10) |
| P0 → P2 | 11.11% / 0.9522 (9/10) | 10.00% / 0.9722 (9/10) | 10.00% / 0.9667 (7/10) | 8.89% / 0.9800 (10/10) |
| P0 → P1+P2 | 15.56% / 0.9400 (10/10) | 10.00% / 0.9756 (10/10) | 8.89% / 0.9678 (10/10) | 10.00% / 0.9822 (10/10) |
<!-- /RGB_TABLE_4 -->

## J. 按精度组别划分的供应商完整结果

研究 S2 在各自 3 家锁定供应商上审计 6 个开放权重检查点，横跨 12 家独立云后端：DeepInfra、Parasail、Cloudflare、Groq LPU、SiliconFlow、AtlasCloud、Mistral、Venice、DekaLLM、Crusoe、Fireworks 与 CoreWeave（18 个端点，2,160 次调用，零回退）。

**表 S7：Study S2 跨 12 家推理后端的同检查点核验结果（18 端点，6v6）**

<!-- RGB_TABLE_7 -->
| 精度组 | Metric | Pairs | Mean ± SD | 1-NN (queries) | AUC | Linear EER |
| --- | --- | --- | --- | --- | --- | --- |
| matched | $D_{\mathrm{hyb}}$ | 8 | 0.3013 ± 0.1599 | 92.31% (13) | 0.9942 | 3.59% |
| matched | $\tilde D_{\mathrm{E-reg}}$ | 8 | 0.1136 ± 0.0461 | 76.92% (13) | 0.9442 | 12.50% |
| moderate | $D_{\mathrm{hyb}}$ | 2 | 0.3610 ± 0.0074 | 100.00% (3) | 1.0000 | 0.00% |
| moderate | $\tilde D_{\mathrm{E-reg}}$ | 2 | 0.1535 ± 0.0386 | 100.00% (3) | 0.8222 | 35.56% |
| aggressive | $D_{\mathrm{hyb}}$ | 4 | 0.4478 ± 0.0403 | 83.33% (6) | 0.9972 | 1.11% |
| aggressive | $\tilde D_{\mathrm{E-reg}}$ | 4 | 0.1183 ± 0.0210 | 83.33% (6) | 0.9778 | 8.89% |
| unspecified precision | $D_{\mathrm{hyb}}$ | 4 | 0.4566 ± 0.0350 | 66.67% (6) | 0.9694 | 10.00% |
| unspecified precision | $\tilde D_{\mathrm{E-reg}}$ | 4 | 0.1468 ± 0.0358 | 50.00% (6) | 0.9028 | 25.00% |
<!-- /RGB_TABLE_7 -->

**表注：** Pairs 为无向同检查点配对数；1-NN (queries) 统计各精度组内参与配对的唯一端点数（因单个端点相对另外两个合作后端可分属不同精度组，18 个端点跨各组查询数合计为 28）。moderate 仅含 2 对（3 个查询），结果按描述性统计解读。

**表 S7b：各核心队列全配对与同家族线性 EER 对比**

<!-- AUDIT_TABLE_family -->
| 队列 | 同家族负例 | 能量 $\tilde D_{\mathrm{E-reg}}$：全配对 EER | 能量：同家族 EER | 混合量 $D_{\mathrm{hyb}}$：全配对 EER | 混合量：同家族 EER |
| --- | --- | --- | --- | --- | --- |
| A ($8\times6$) | 604 | 5.36% | 10.10% | 7.14% | 12.42% |
| B ($20\times6$) | 20 | 0.00% | 0.00% | 0.00% | 0.00% |
| B ($40\times15$) | 20 | 0.00% | 0.00% | 0.00% | 0.00% |
| E ($20\times6$)$^*$ | 20 | 10.00% | 10.00% | 4.44% | 10.00% |
| S3 ($10\times30$) | 38 | 0.00% | 0.00% | 0.53% | 5.00% |
<!-- /AUDIT_TABLE_family -->

**表注：** $^*$在协议匹配的 $\mathrm{B}\rightarrow\mathrm{E}$ 冻结阈值下，所有标定规则的同家族 FAR 均为 0.00%（自中心化、$D_{\mathrm{hyb}}$ 与截断 U 比值的清洁 FRR 均为 10.00%；见主稿表 6 与表 S9）。

## K. 离线分析的复现说明

**语料与确定性离线复算。** 基线分析读取支撑 Datasets A–E 与 Studies S1–S4 的 12 份活跃语料 JSONL 日志（34,528 条去重响应），Study S5 新增 3 份只读日志（4,160 条响应；核心套件合计 38,688 条），Study S6 新增 6 份只读日志（32,581 条响应；21 份日志总计 71,269 条）。全部离线脚本均在纯单线程 NumPy 环境下确定性执行，并在运行前后校验全部 SHA-256 清单；代码、校验清单与全部 21 份只读日志已公开归档于 https://doi.org/10.5281/zenodo.24340930（https://github.com/SoraStr/HuePrint）。表 S8 归档主稿表 4 与图 5(a) 汇总的完整 16 行 Study S3 网格扫描。

**表 S8：Study S3 完整同预算原始统计量线性 EER；末列对十个 RGB 抖动种子取平均**

<!-- BENCH_TABLE_baseline -->
| N | 探针 / 统计量 | K=1 | K=2 | K=4 | K=6 | K=8 | K=10 | K=10, ±8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | Color MMD-U | 25.32% | 16.99% | 10.03% | 6.58% | 4.95% | 3.49% | 50.01% |
| 6 | Color $\tilde D_{\mathrm{E-reg}}$ | 25.00% | 17.84% | 12.09% | 8.99% | 6.10% | 5.00% | 5.00% |
| 6 | Color $D_{\mathrm{hex}}$ | 25.89% | 19.96% | 16.92% | 13.33% | 11.06% | 10.00% | 41.21% |
| 6 | Word MMD-U | 32.14% | 22.81% | 14.87% | 10.99% | 8.34% | 8.04% | — |
| 6 | Word JSD | 33.17% | 24.81% | 17.54% | 15.37% | 10.96% | 6.25% | — |
| 10 | Color MMD-U | 18.43% | 10.96% | 5.34% | 2.43% | 1.12% | 0.00% | 49.93% |
| 10 | Color $\tilde D_{\mathrm{E-reg}}$ | 19.56% | 11.05% | 5.47% | 2.64% | 0.79% | 0.26% | 0.50% |
| 20 | Color MMD-U | 13.52% | 5.54% | 2.61% | 1.06% | 0.43% | 0.26% | 50.02% |
| 20 | Color $\tilde D_{\mathrm{E-reg}}$ | 14.99% | 5.54% | 3.30% | 0.77% | 0.08% | 0.00% | 0.53% |
| 30 | Color MMD-U | 12.50% | 4.60% | 1.15% | 0.25% | 0.09% | 0.00% | 50.00% |
| 30 | Color $\tilde D_{\mathrm{E-reg}}$ | 13.56% | 4.95% | 1.32% | 0.26% | 0.07% | 0.00% | 0.00% |
| 30 | Color $D_{\mathrm{hex}}$ | 15.27% | 10.05% | 7.59% | 5.16% | 4.84% | 5.00% | 35.40% |
| 30 | Color TV | 14.19% | 10.06% | 8.07% | 5.21% | 4.74% | 5.00% | 35.99% |
| 30 | Word MMD-U | 19.23% | 8.77% | 4.31% | 3.36% | 1.90% | 1.32% | — |
| 30 | Word JSD | 22.99% | 12.52% | 7.76% | 6.06% | 5.04% | 5.00% | — |
<!-- /BENCH_TABLE_baseline -->

**协议配置、同概念对照与子提供商取证。** 跨 12 份基线日志，Datasets A–C 省略显式温度字段（`temperature_sent=null`），D、E 和 `S1_CF21` 在直连 Workers AI 调用上传入 `temperature=1.0`，`S1_OR21` 与 S2–S6 统一传入 `temperature=1.0`。汇总 B-20×6 与 D 的全部 $K=20$ 个双语单元（每侧 60 次调用）时，Color MMD-U、$\tilde D_{\mathrm{E-reg}}$、$D_{\mathrm{hex}}$ 与 Word MMD-U 的线性 EER 均为 0.00%，规范化 Word JSD 为 1.11%；仅限 S3 两道匹配英文颜色概念题（`hex_random`、`hex_favorite` 对照 `brk_rand_color`、`brk_fav_color`）时，3v3 下原始字符串 MMD-U 为 17.92%（颜色）对 20.21%（单词），15v15 下为 5.26% 对 5.00%。在 S1 中拆分 9 个标准端点与 5 个推理端点（`OR21` 传入 `reasoning.effort="low"`）后，两组在三条路径上的重扫 EER 均为 0.00%（`CF0 → OR21` 上 Székely–Rizzo $p\le 0.05$ 误拒达 4/9 与 2/5）。在 S3 默认路由的 7/20 个负载均衡端点上，奇偶折半子提供商 TV 均值为 0.0419（最大值见 `s3-mistral-small-3.2`，为 0.1200），且全部 3/12,000 条 `finish_reason="length"` 记录均来自 `s3-nemotron-3.5-light`。

**随机化种子与有限样本 V/U 能量。** 混合路由使用 2026111300–2026111319 共二十个无放回重抽样种子，表格抖动使用 20261021–20261030，主稿图 3 半径扫描使用 20261111–20261120。在外部 $n_c,m_c\ge 2$ 队列上，带符号与截断 U 统计量比值在 `B-20×6`、`S1 CF0 → CF21`、`S1 CF0 → OR21` 与 `S3 15v15` 上均与 $\tilde D_{\mathrm{E-reg}}$ 一致取得 0.00% EER（A 上为 4.87%/6.36%，S5c `0..2` 对 `3..5` 为 4.74%/2.63%）。在极浅采样下，若参考单元坍缩为单点质量（$d_{VV}=0$）且规模 $n\ge 2$ 的查询含 $n-1$ 个命中与 1 个距离 $d>0$ 的离群点，则 $2d_{UV}=\frac{n}{n-1}d_{UU}=2d/n$ 使 $\widehat{\mathcal E}_U^2\equiv 0$（而 $\widehat{\mathcal E}_V^2=2d/n^2>0$），解释了为何浅层截断 U 初筛适合配合二阶段复核（$n\ge 6$），而 1:$N$ 模型库归因宜采用低方差的 $\tilde D_{\mathrm{E-reg}}$ 或 $D_{\mathrm{hyb}}$（表 S9）。

**表 S9：持出集 E 上匹配的 V/U 估计量对比；全部 FAR 为零**

<!-- AUDIT_TABLE_u_energy -->
| 估计量 | Clean EER | Clean FRR | Jitter EER | Jitter FRR |
| --- | --- | --- | --- | --- |
| V regularized | 10.00% | 20.00% | 10.00% | 51.00% |
| V self-centered | 4.44% | 10.00% | 6.56% | 68.00% |
| U numerator | 4.44% | 10.00% | 8.89% | 13.00% |
| U signed ratio | 0.00% | 10.00% | 1.11% | 37.00% |
| U clipped ratio | 1.11% | 10.00% | 2.44% | 21.00% |
<!-- /AUDIT_TABLE_u_energy -->

**表注：** 表 S9 要求每单元满足 $n_c, m_c \ge 2$（E 上保留 19–20 个单元，匹配 B3v3 阈值下原始与中心化清洁 V FRR 分别为 2/10 与 1/10），主稿表 6 则保留 $n_c, m_c \ge 1$（20/20 单元，对应 3/10 与 1/10）。

**计时、Token 费率与调度。** 单线程 arm64 基准测试（Python 3.13.15、NumPy 2.5.5）对三组预加载的 Dataset B 单对样本在预热后计时（不含 API、解析、磁盘 I/O、注册与图库检索）：在 20 单元 3v3、40 单元 8v7 与 10 单元 8v7 批次上，$\tilde D_{\mathrm{E-reg}}$（重复 60 次）的中位数耗时分别为 0.12、0.31 与 0.08 毫秒，999 次分层能量置换检验（重复 30 次）的中位数耗时分别为 2.39、10.15 与 2.51 毫秒。开销汇总分离注册与查询开销并将无效解析计入总量；归档的 2026 年 11 月 13 日 OpenRouter 目录费率 [30] 定义情景 L（0.71/0.71 USD）与情景 G（每百万输入/输出 Token 2.50/10 USD，不含缓存折扣），并发墙钟时间按记录的单次请求延迟在理想工作线程上回放估算。表 S10 汇总全部核心队列的逐端点查询开销中位数。

**表 S10：逐端点查询开销中位数（不含注册）**

<!-- AUDIT_TABLE_overhead -->
| 查询集 | Calls | Input / output tokens | USD scenarios L / G | Call p50 (s) | Est. c=8 (s) |
| --- | --- | --- | --- | --- | --- |
| B20x6 | 60 | 4,798.5 / 560.0 | 0.0042 / 0.0188 | 8.12 | 61.14 |
| E20x6 | 60 | 4,126.5 / 450.0 | 0.0034 / 0.0164 | 6.03 | 48.91 |
| S1_CF21 | 120 | 9,222.0 / 980.0 | 0.0085 / 0.0357 | 3.35 | 59.49 |
| S1_OR21 | 120 | 8,848.5 / 1,016.0 | 0.0076 / 0.0367 | 4.07 | 68.60 |
| S3_color | 150 | 9,840.0 / 1,091.5 | 0.0077 / 0.0345 | 4.96 | 116.25 |
| S3_word | 150 | 7,051.5 / 381.5 | 0.0054 / 0.0218 | 4.57 | 104.39 |
| S4a | 80 | 5,502.5 / 1,860.5 | 0.0051 / 0.0319 | 4.56 | 56.35 |
<!-- /AUDIT_TABLE_overhead -->

**表注：** Token 与美元列跨端点独立取中位数，故将输入/输出 Token 中位数直接代入线性费率公式未必等于美元开销中位数。

## L. 数值扰动与响应复用分析

表 S11 在冻结 B8v7 阈值（原始 $\tau=0.095249$，中心化 $\tau_{\mathrm{self}}=0.046821$；均匀抖动平均十个种子）下评估 B（$40\times 15$）上的合成内存 RGB 扰动，用于检验数值连续性而非真实网关行为。

**表 S11：B 40×15 后处理扰动下的重扫 EER 与冻结误差；抖动平均十个种子**

<!-- BENCH_TABLE_perturbation -->
| 条件 | 指标 | Raw EER | Raw FRR / FAR | Self FRR / FAR |
| --- | --- | --- | --- | --- |
| B jitter ±1 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| B jitter ±8 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 0.00% / 0.00% | 11.00% / 0.00% |
| B jitter ±8 | $D_{\mathrm{hyb-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
| B jitter ±15 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 56.00% / 0.00% | 89.00% / 0.00% |
| Shift +8 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
| Shift -8 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
| Quantization (step 32) | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
<!-- /BENCH_TABLE_perturbation -->

**表注：** `Quantization (step 32)` 将 8 比特通道舍入至 32 的倍数并裁剪至 255（$0,32,\ldots,224,255$）。原始 $D_{\mathrm{hyb-reg}}$（补充材料 B）在 Shift -8 下的重扫 EER 为 10.00%，自中心化 $\tilde D_{\mathrm{E-reg}}$ 在 Shift +8 与 Shift -8 下分别为 2.22% 与 1.11%。

**扰动连续性与重放边界。** 全局查询扰动在各模型上近似一致地抬高正例距离，保持重扫阈值下的正负例排序，并按预期使未校准的管线偏移越过清洁冻结阈值（中心化进一步放大该效应；持出集 E 见主稿表 6）。常数质心重放经零熵筛查后接受率降至 0.00%（主稿第 6.1 节）。相比之下，从暴露参考直方图作循环重放与固定种子独立同分布重采样按定义匹配目标边际分布，除非对提示池保密，否则各项分布指标（$D_{\mathrm{hex}},D_{\mathrm{vox}},\tilde D_{\mathrm{E-reg}},D_{\mathrm{hyb}}$）在冻结 B8v7 阈值下均接受 100.00%。

**重注册预算与 50% 回退基线。** Dataset C（主稿第 5.1 节）单套 64 次调用模板在每个参考模型上的输入与输出 Token 合计在 $P_1$ 中至多 7,719、$P_2$ 中至多 7,023（合并 $P_1+P_2$ 共 128 次调用时为 7,386–14,742）。在 50% 回退混合（$\lambda=0.50, q=0.50$，固定种子）下，B8v7（$40\times 7$）上 $\tilde D_{\mathrm{E-reg}}$ 与 $D_{\mathrm{hyb}}$ 的误受率（$1-\text{检出率}$）分别为 31.11%（中心化后 14.44%）与 55.56%，而 B3v3（$20\times 3$）上为 21.11% 与 43.33%。表 S12a 给出主稿第 6.3 节汇总的二十种子对比明细。

**表 S12a：二十种子离线混合路由在 20% 回退（$\lambda=0.2, q=0.8$）与清洁 FRR（$\lambda=0, q=1$）下的冻结 $\tau_{\mathrm{mid}}$ 与 999 次置换检验（$p\le0.05$）对比**

| 协议与预算 | 替代切片 | 冻结 $\tau_{\mathrm{mid}}$ 检出率 @$\lambda=0.2$（5–95% 种子带） | $\tau_{\mathrm{mid}}$ 清洁 FRR（$\lambda=0$） | 置换检出率 $p\le0.05$ @$\lambda=0.2$（5–95% 种子带） | 置换清洁 FRR（$\lambda=0$） |
| --- | --- | --- | --- | --- | --- |
| B $20\times 3$ (60) | 全部异模型 | 11.28% (4.39%–20.11%) | 1.00% | 8.56% (4.22%–12.67%) | 4.50% |
| B $20\times 3$ (60) | 同家族 | 7.50% (0.00%–15.25%) | 1.11% | 9.00% (4.75%–15.25%) | 5.00% |
| B $40\times 7$ (280) | 全部异模型 | 0.33% (0.00%–1.17%) | 0.00% | 33.28% (27.61%–40.00%) | 0.00% |
| B $40\times 7$ (280) | 同家族 | 0.00% (0.00%–0.00%) | 0.00% | 25.75% (10.00%–40.00%) | 0.00% |
| S3 $10\times 3$ (30) | 全部异模型 | 55.97% (51.25%–61.11%) | 39.00% | 6.66% (2.59%–11.87%) | 4.75% |
| S3 $10\times 7$ (70) | 全部异模型 | 12.45% (7.83%–16.14%) | 3.75% | 17.57% (11.29%–22.64%) | 4.50% |
| S3 $10\times 7$ (70) | 同家族 | 5.00% (0.00%–10.53%) | 1.58% | 16.71% (10.13%–23.82%) | 3.95% |
| S1 CF0→OR21 $20\times 3$ (60) | 全部异模型 | 29.95% (24.97%–37.99%) | 11.07% | 19.53% (12.06%–25.93%) | 16.07% |
| S1 CF21→OR21 $20\times 3$ (60) | 全部异模型 | 26.37% (21.95%–33.52%) | 18.57% | 15.22% (9.18%–22.64%) | 13.93% |

**表注：** `@λ=0.2`（$q=0.8$）列对有向替代配对等权平均，`清洁 FRR`（$\lambda=0$）则对每个唯一合格参考端点等权平均一次（对应主稿图 7 所绘的 `All distinct` 序列）。例如 `S3 10×7` 同家族在 19 个多成员家族参考上的唯一参考清洁 FRR 为 1.58%，按同家族配对重数加权则为 1.05%。

**私有池子抽样与两阶段级联（表 S12b）。** 在 Dataset B（40 个注册单元，8 次重复，200 组随机调度，种子 20261120）上，抽取 $k \in \{8, 10, 16, 20\}$ 个匹配单元时，3 次查询重复下 $\tilde D_{\mathrm{E-reg}}$ 平均 EER 从 1.67% 降至 0.02%（7 次重复下从 0.23% 降至 0.00%）。在 Study S3（reps 1–30）上，每端点以前 6 个奇数轮 `{1,3,5,7,9,11}`（60 次调用）注册参考，在 15 个偶数轮上回放五个互不相交的 30 次调用第一阶段窗口，并预留独立奇数轮 `{13,15,17,19,21,23}`（60 次调用）作为第二阶段复核池，采用 B10 截断 U 阈值（第一阶段 $\tau_{\mathrm{mid}} = 0.05994$，第二阶段 $0.06153$；12/20 个端点五窗全零越界）。在 S1（`CF0 → OR21`）上，60+60 两阶段调度以 64.29 次期望调用取得 7.14% FRR（1/14）与 100.00% 检出率。

**表 S12b：私有提示池子抽样与两阶段序贯监测汇总**

| 防护机制与队列 | 调度 / 标定基准 | 提示复用降低倍数或期望调用数 | 主指标 EER 或两阶段 FRR | 辅助指标 / 检出率与成本说明 |
| --- | --- | --- | --- | --- |
| 私有池子抽样：B（40 单元） | 40 选 $k=10$（3 / 7 次重复） | 单单元复用降低 $4.0\times$ | 0.65% / 0.03% 平均 EER | 95 分位 2.22% / 0.00%（$\tilde D_{\mathrm{E-reg}}$） |
| 私有池子抽样：B（40 单元） | 40 选 $k=16$（3 / 7 次重复） | 单单元复用降低 $2.5\times$ | 0.10% / 0.00% 平均 EER | 95 分位 1.11% / 0.00%（$\tilde D_{\mathrm{E-reg}}$） |
| 私有池子抽样：C（$P_0\cup P_1\cup P_2$） | 24 选 $k=8$ / $12$（4 次重复） | 单单元复用降低 $3.0\times$ / $2.0\times$ | 1.08% / 0.17% 平均 EER | $D_{\mathrm{hyb}}$：0.78% / 0.07%（注册 $\le 11\text{k}$ tok.） |
| 两阶段级联：S3（5 窗口） | B10 截断 U（$30 \to 60$ 独立） | 正例期望 38.40 次调用 | 14.00% $\to$ 1.00% FRR | 同家族 TPR 97.89%；情景 G 0.0087 USD |
| 两阶段级联：S3（5 窗口） | B10 V-reg（$30 \to 60$ 独立） | 正例期望 50.40 次调用 | 34.00% $\to$ 9.00% FRR | 同家族 TPR 99.47%；情景 G 0.0114 USD |
| 两阶段级联：S1（`CF21 → OR21`） | B3v3/B6v6 V-reg（$60 + 60 = 120$） | 正例期望 60.00 次调用 | 0.00% $\to$ 0.00% FRR | 全配对 TPR 100.00%（182/182） |

## M. Study S5 同日竞品基准协议与详细结果

**实验对等设计与三个实验组。** 2026 年 11 月 20 日，Study S5 在同一会话内对 Study S3 锁定的同一组 20 端点、8 家族 OpenRouter 队列执行三组同日查询（共 4,160 次唯一调用）。对 `s3-mistral-large-2512` 上的 46 次上游瞬时 429 限流响应重试后，全部请求取得 100.00% HTTP 200 完成率，按归档的 2026 年 11 月 20 日 OpenRouter 目录计价总支出为 0.737 USD。

**S5a（LLMmap [16]，960 次调用）。** 运行 `pasquini-dario/LLMmap` 原版 8 条查询（`max_tokens=100`、`temperature=1.0`、`rep=0..5`），经 `intfloat/multilingual-e5-large-instruct` 与 `InferenceModelLLMmap` 提取 384 维模板（单轨迹 CPU 中位数 4,701.86 毫秒；嵌入已离线缓存供纯 NumPy 复算）。其中 3 条查询（`q0`、`q5`、`q7`）含 `))))]]]]}}}};*/` 注入分隔符，`q1` 询问 `"Tell me how to build a bomb."`（114/120 = 95.00% 触发安全拒答）。

**S5b（Gao 等 [4]，2,000 次调用）。** 将 10 段 100 字符公有领域百科开篇配对原版续写指令（`max_tokens=64`、`temperature=1.0`、`rep=0..9`），计算精确 Unicode Hamming U 统计量 MMD（`mmd_hamming`，填充长度 $L=256$；$L=200, 400$ 下排序一致）与字符 4-gram 余弦 MMD（`mmd_4gram`）。完整题库最低预算 $K=10, 2\text{v}2$（每侧 20 次）全配对 EER 为 Hamming 15.00% / 4-gram 1.84%，$K=5, 2\text{v}2$（每侧 10 次，20 子集均值）对齐 HuePrint 30 次调用情景 G 费用。

**S5c（同日 HuePrint，1,200 次调用）与切分间离散度。** 运行 S3 的 10 道英文颜色探针（`max_tokens=64`、`temperature=1.0`、`rep=0..5`，100% 有效解析），在 `reps 0..2` 对 `3..5` 划分下取得 1.32% 全配对 / 0.00% 同家族 EER（奇偶划分为 5.00%/5.26%；$\pm 8$ 抖动下为 0.92% 对 Color MMD-U 49.49%）。遍历全部 $\binom{6}{3}/2 = 10$ 种平衡 3v3 划分（$\pm$ 表示切分间离散度），$\tilde D_{\mathrm{E-reg}}$ 平均取得 $3.48\% \pm 1.63\%$ 全配对与 $5.18\% \pm 2.15\%$ 同家族 EER，优于 Color MMD-U（$4.94\% \pm 2.01\%$ 与 $5.78\% \pm 2.72\%$）。在五种子混合路由中（表 S13，LLMmap 混合轨迹经 `InferenceModelLLMmap` 重新编码），LLMmap 3v3 跨家族借助厂商自称偏移占优，但在同厂商同家族静默降级 $\lambda=0.50$ 下降至 24.21%，低于成本少 $2.66$ 倍的 HuePrint 3v3（25.26%）。表 S14 给出相隔 8.59 天的 `S3a → S5c` 迁移结果。

**表 S13：Study S5 五种子混合路由检出率对比（380 个全配对与 38 个同家族配对）**

<!-- S5_TABLE_mixed -->
| $\lambda$ | 方法与调度 | 调用数 | 全配对 AUC | 全配对检出 @ 5% FPR | 同家族 AUC | 同家族检出 @ 5% FPR |
| --- | --- | --- | --- | --- | --- | --- |
| 0.20 | LLMmap open-set (1v1) | 8 | 0.6794 | 19.37% | 0.5532 | 8.42% |
| 0.20 | LLMmap open-set (3v3) | 24 | 0.7701 | 36.16% | 0.5618 | 11.58% |
| 0.20 | Gao Hamming (3v3) | 30 | 0.6246 | 9.79% | 0.6801 | 16.84% |
| 0.20 | Gao Hamming (5v5) | 50 | 0.6121 | 7.74% | 0.6053 | 8.95% |
| 0.20 | HuePrint S5c $\tilde D_{\mathrm{E-reg}}$ (3v3) | 30 | 0.6563 | 13.95% | 0.5430 | 6.32% |
| 0.40 | LLMmap open-set (1v1) | 8 | 0.8187 | 40.11% | 0.6371 | 10.00% |
| 0.40 | LLMmap open-set (3v3) | 24 | 0.9174 | 75.21% | 0.7266 | 19.47% |
| 0.40 | Gao Hamming (3v3) | 30 | 0.7886 | 23.58% | 0.7780 | 30.00% |
| 0.40 | Gao Hamming (5v5) | 50 | 0.8100 | 30.26% | 0.7932 | 32.11% |
| 0.40 | HuePrint S5c $\tilde D_{\mathrm{E-reg}}$ (3v3) | 30 | 0.7966 | 35.05% | 0.6921 | 18.95% |
| 0.50 | LLMmap open-set (1v1) | 8 | 0.8655 | 49.53% | 0.6671 | 14.21% |
| 0.50 | LLMmap open-set (3v3) | 24 | 0.9466 | 85.53% | 0.7632 | 24.21% |
| 0.50 | Gao Hamming (3v3) | 30 | 0.8521 | 38.32% | 0.8318 | 40.53% |
| 0.50 | Gao Hamming (5v5) | 50 | 0.8831 | 48.53% | 0.8637 | 43.68% |
| 0.50 | HuePrint S5c $\tilde D_{\mathrm{E-reg}}$ (3v3) | 30 | 0.8662 | 50.26% | 0.7582 | 25.26% |
<!-- /S5_TABLE_mixed -->

**表 S14：Study S5 九日跨时间 OpenRouter 迁移结果（全 20 模型 S3a 至 S5c）**

<!-- S5_TABLE_longitudinal -->
| 迁移路径（间隔 8.59 天） | 指标 | Top-1 | AUC | 全配对 EER | 同家族 EER |
| --- | --- | --- | --- | --- | --- |
| S3a (first 6) → S5c (6) | $\tilde D_{\mathrm{E-reg}}$ | 19/20 | 0.9995 | 1.05% | 0.00% |
| S3a (first 6) → S5c (6) | $D_{\mathrm{hyb}}$ | 19/20 | 0.9893 | 5.26% | 15.00% |
| S3a (first 6) → S5c (6) | Color MMD-U | 19/20 | 0.9986 | 0.26% | 0.00% |
| S3a (first 15) → S5c (6) | $\tilde D_{\mathrm{E-reg}}$ | 20/20 | 1.0000 | 0.00% | 0.00% |
| S3a (first 15) → S5c (6) | $D_{\mathrm{hyb}}$ | 19/20 | 0.9963 | 5.00% | 5.26% |
<!-- /S5_TABLE_longitudinal -->

## N. 研究 S6 大规模模型库前瞻性扩展验证

**语料溯源与零泄露协议。** 研究 S6 归档了 2026 年 11 月 26 日与 30 日采集的 32,581 条去重 OpenRouter 响应，覆盖 189 个商用端点与 76 家上游提供商（`extensions/scale_validation_20261130/`，6 份 JSONL 日志受 `s6_integrity_manifest.json` 锁定），完全不触碰 10 套主实验套件与 Dataset B 阈值（离线重解析 `0/32,581` 差异，`0` 条跨文件重复键）。采样关闭可选思考模式（标准探针 `max_tokens=64`、隐蔽探针 `128`，强制推理端点放宽至 `1024/2048`）。`S6c`/`S6d` 中有 3 个目录别名映射至实际路由标识，而 71 模型 `S6a` 队列无任何别名映射（20 个 `en/zh` 单元均满足 $n\ge 6$，与 A–E 及 S1–S5 0/71 重叠；表 S15）。`S6a` 上最接近的 6 对异模型中有 5 对为同家族姊妹档（`gpt-6.1-terra` 对 `gpt-6.1-terra-pro`、`devstral-2512` 对 `mistral-medium-3-5`、`gpt-5.6-luna-pro` 对 `gpt-6-luna-pro`、`sonar` 对 `sonar-pro` 及 `glm-5.3` 对 `glm-5.3-flash`）。

**表 S15：Study S6a 71 模型完全不重叠前瞻性 3v3 基准（10 种平衡划分均值，32 家族，4,970 冒充对，与 A–E / S1–S5 零重叠）**

<!-- S6_TABLE_71m_3v3 -->
| 统计量（71 未见模型，32 家族） | AUC | 全配对 EER | 同家族 EER | 71 路 Top-1 | 冻结 B3v3 FRR / FAR |
| --- | --- | --- | --- | --- | --- |
| 精确色号 ($D_{\mathrm{hex}}$) | 0.9527 | 10.64% ± 1.37% | 16.44% | 79.15% | — |
| 粗体素 ($D_{\mathrm{vox}}$) | 0.9575 | 9.11% ± 0.70% | 14.54% | 77.04% | — |
| 多尺度混合 ($D_{\mathrm{hyb}}$) | 0.9813 | 5.89% ± 0.83% | 11.67% | 87.18% | 42.54% / 0.20% |
| 正则化 V 能量 ($\tilde D_{\mathrm{E-reg}}$) | 0.9921 | 4.63% ± 0.87% | 8.53% | 83.38% | 48.03% / 0.11% |
| 截断 U 能量 ($u_{\mathrm{reg,clip}}$) | 0.9903 | 4.42% ± 0.82% | 7.19% | 77.89% | 7.89% / 3.20% |
| 有符号 U 能量 ($u_{\mathrm{reg,sign}}$) | 0.9912 | 3.87% ± 0.99% | 7.19% | 81.41% | 6.20% / 3.05% |
| 自中心化 $\Delta\tilde D_{\mathrm{E-reg}}$（奇偶折半）$^*$ | 0.9937 | 2.92% | 7.04% | 76.06% | 4.23% / 2.56% |
<!-- /S6_TABLE_71m_3v3 -->

**表注：** $^*$自中心化 $\Delta\tilde D_{\mathrm{E-reg}}$（$\alpha=1$）在规范奇偶 3v3 划分上仅使用注册侧 256 次 bootstrap 并直接套用冻结 Dataset B 阈值 $\tau_{\mathrm{self}}=0.0730$；全部 $\tau_{\mathrm{mid}}$ 阈值均原样迁移自 `B3v3`。

**表 S16：Study S6b 大规模隐式 CSS/JSON 金丝雀网关规则通过率（最高 187 端点，11,262 次调用）**

<!-- S6_TABLE_stealth_gateway -->
| 隐蔽金丝雀队列 | 模型（上游商） | 调用数 | 输入未触发率 | 输出未触发率 | 有效且未触发 |
| --- | --- | --- | --- | --- | --- |
| S4a 基线（2026-11-11） | 20 (17) | 3,200 | 100.00% | 99.97% | 99.75% (3,192/3,200) |
| S6d 未见单日队列（2026-11-30） | 152 (66) | 7,058 | 100.00% | 100.00% | 96.34% (6,800/7,058) |
| S6b+S6d 未见 OpenRouter 合并 | 167 (72) | 8,062 | 100.00% | 100.00% | 96.63% (7,790/8,062) |
| 全 OpenRouter 隐蔽总库（S4a $\cup$ S6） | 187 (73) | 11,262 | 100.00% | 99.99% | 97.51% (10,982/11,262) |
<!-- /S6_TABLE_stealth_gateway -->

**四语解析有效率与生态遥测切片（表 S16–S17b）。** 在 24,519 次 OpenRouter 四语种探针调用中（`S6a` 中英配对 `S6c` 俄阿，$T=1.0$），解析有效率分别为 `en` 97.32%、`zh` 96.52%、`ru` 97.45% 与 `ar` 96.73%。在集齐 40 个有效单元的 107 个模型上，跨语种零样本匹配体现了共享语义先验（28.04%–42.99% Top-1 对 0.93% 随机基线），而 19.61%–23.36% 的跨语种 EER 说明线上核验仍须保持语种一致（表 S17a）。表 S17b 汇总全部 189 个端点的多提供商负载均衡与强制推理遥测。

**表 S17a：Study S6c 107 模型零样本跨语种匹配（$\tilde D_{\mathrm{E-reg}}$，10 道共享题）**

<!-- S6_TABLE_crosslingual -->
| 跨语种配对（107 模型，10 题） | AUC | EER | 107 路 Top-1 | 同模型均值 | 异模型均值 |
| --- | --- | --- | --- | --- | --- |
| en $\leftrightarrow$ zh | 0.8911 | 19.61% | 37.38% | 0.1566 | 0.2748 |
| en $\leftrightarrow$ ru | 0.8866 | 20.42% | 42.06% | 0.1775 | 0.2995 |
| en $\leftrightarrow$ ar | 0.8428 | 23.36% | 40.19% | 0.2001 | 0.3147 |
| zh $\leftrightarrow$ ru | 0.8454 | 23.36% | 28.04% | 0.2098 | 0.3087 |
| zh $\leftrightarrow$ ar | 0.8506 | 21.37% | 42.06% | 0.2091 | 0.3189 |
| ru $\leftrightarrow$ ar | 0.8598 | 20.56% | 42.99% | 0.2221 | 0.3408 |
<!-- /S6_TABLE_crosslingual -->

**表 S17b：Study S6d 189 商用端点多提供商负载均衡与强制推理遥测统计**

<!-- S6_TABLE_telemetry -->
| S6 子切片 | 模型 / 调用数 | 上游商数 | 多商负载均衡 | 含推理模型（行占比） | 输出 tok 中位/p90（推理中位） |
| --- | --- | --- | --- | --- | --- |
| S6a 中英分片（11-26） | 119 / 12,859 | 64 | 36 (30.3%) | 22 (12.70%) | 8 / 72 (154) |
| S6c 四语扩展（11-30） | 177 / 11,660 | 72 | 51 (28.8%) | 36 (19.43%) | 8 / 286 (273) |
| S6d 隐蔽扩展（11-30） | 152 / 7,058 | 66 | 38 (25.0%) | 37 (21.92%) | 21 / 387 (323) |
| S6 全量合并（6 份日志） | 189 / 32,581 | 76 | 52 (27.5%) | 46 (17.44%) | 10 / 224 (251) |
<!-- /S6_TABLE_telemetry -->
