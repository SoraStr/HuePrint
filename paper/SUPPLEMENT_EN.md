# Supplementary Material for "Talk Is Cheap, Show Me Your Colors: Low-Budget Consistency Auditing for Aggregated LLM Services"

This supplement provides the color-chart sensitivity analysis, fixed-weight regularization and side-channel decontamination ablations, endpoint labels, verbatim probe batteries, stability proofs, and extended validation tables. All analyses run offline over the 21 SHA-256-locked corpus JSONL logs (12 baseline + 3 Study S5 logs totaling 38,688 core calls, plus 6 Study S6 logs totaling 32,581 prospective catalog calls; 71,269 cloud responses overall) matching the main manuscript. Citations [4], [16], and [25]–[30] retain their main-manuscript numbers, and [31]–[33] are supplement-only references.

## A. Color Charts and Sensitivity

**Uniformly scaled D65 CIELAB control.** Standard D65-relative sRGB-to-CIELAB conversion [25], [31], [32] (piecewise linear/power transfer without D50 adaptation) is injective on the 8-bit grid, but its nonlinear perceptual warping shifts finite-sample energy rankings relative to linear RGB100. Table S1 applies a single frozen isotropic scale ($0.7658$, fitted from within-cell pairwise distances in B-20×6 enrollment data alone), mapping $\delta_0=15$ to native CIELAB $\delta_*=19.59$ without channelwise scaling or clipping.

**TABLE S1: Regularized-Energy EER / AUC in RGB100 and Uniformly Scaled CIELAB**

<!-- BENCH_TABLE_charts -->
| Dataset | Condition | RGB100 EER / AUC | CIELAB EER / AUC |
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



## B. Regularization at Fixed Weights

Here $D_{\mathrm{hyb-reg}} = 0.35 D_{\mathrm{vox}} + 0.25 D_{\mathrm{hex}} + 0.25 \tilde D_{\mathrm{E-reg}} + 0.15 D_{\mathrm{side}}$ replaces the unregularized energy component $\bar D_{\mathrm E}$ in $D_{\mathrm{hyb}}$ with $\tilde D_{\mathrm{E-reg}}$ while holding the four mixture weights $(0.35, 0.25, 0.25, 0.15)$ fixed (main manuscript Section 3.3, Eq. (3)).

**TABLE S2: Linear EER for Regularization at Fixed Hybrid Weights**

<!-- BENCH_TABLE_hybrid -->
| Protocol | $\bar D_{\mathrm E}$ | $\tilde D_{\mathrm{E-reg}}$ | $D_{\mathrm{hyb}}$ | $D_{\mathrm{hyb-reg}}$ |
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

D contains word responses, so color energy and color hybrids are undefined there. Leave-one-out family attribution over multi-member-family endpoints (50 of 56 in A and 9 of 10 in E, excluding singleton-family models) also differs from binary verification. Regularizing energy ($\bar D_{\mathrm E} \to \tilde D_{\mathrm{E-reg}}$) raises accuracy from 31/50 to 35/50 on A (both hybrids score 36/50) and from 2/9 to 6/9 on E (both hybrids score 7/9).

**RGB coordinate-permutation control on Dataset A.** To separate true semantic RGB proximity from generic continuous smoothing over arbitrary coordinates, we randomly permute the RGB100 coordinates assigned to Dataset A's 591 unique parsed `#RRGGBB` literals across 10 fixed seeds (`20261201`–`20261210`). Every bijection preserves per-endpoint parse validity, exact hex multiplicities, and $D_{\mathrm{hex}}$'s 10.71% linear EER. Shuffling palette coordinates degrades $\tilde D_{\mathrm{E-reg}}$ on all 10 seeds from 5.36% EER (0.9872 AUC) to $7.59\%\pm 0.60\%$ EER (range 7.14%–8.83%, mean 0.9773 AUC; $\bar D_{\mathrm E}$ shifts from 4.77% to $8.57\%\pm 1.28\%$), while leave-one-out 1-NN family attribution drops from 35/50 (70.00%) to a mean of 23.5/50 (47.00%), approaching exact string MMD (42.00%).

**Syntax and reasoning-envelope decontamination.** In $D_{\mathrm{side}}$, hex letter-case tags assign `numeric_only` when a valid `#RRGGBB` literal contains only digits `0`–`9`, and reasoning-length bins read `usage.reasoning_tokens` when present before falling back to visible reasoning character counts. Stripping API reasoning fields (`content_only_no_envelope`) lowers genuine mean $D_{\mathrm{side}}$ on cross-gateway S1 (`CF0 → OR21`) from 0.1118 to 0.0161 while leaving Study S2 6v6 $D_{\mathrm{hyb}}$ EER unchanged at 5.93% (0.9864 AUC, 17/18 Top-1). Merging `numeric_only` into `upper` (`pure_content_syntax`) further lowers S2 6v6 $D_{\mathrm{hyb}}$ EER to 5.56% (S1 `CF0 → OR21` genuine mean $D_{\mathrm{side}}$: 0.0064), and omitting $D_{\mathrm{side}}$ entirely (`color_composite_no_side`) still reaches 9.63% 6v6 EER on S2 (17/18 Top-1), outperforming single-scale $\tilde D_{\mathrm{E-reg}}$ and Color MMD-U (both 16.67%).

<!-- SUPPLEMENT_INVENTORY -->

## C. Complete Endpoint Inventory and Label Provenance

This table lists all 56 Dataset A endpoints, with 48 responses each. Identifiers, declared models, and returned model strings are recorded verbatim from the frozen API response log; family and vendor groupings follow the versioned `config/family_map.json` mapping.

Sources: `data/census_40models.jsonl` (56 endpoints, 2,688 records) and `config/family_map.json`. CF-W denotes Cloudflare Workers AI; CF-G denotes Cloudflare AI Gateway. The provider field for CF-G rows is a target alias and does not independently identify the backend.

**TABLE S3: Dataset A Endpoint Labels**

| Endpoint ID / declared model | Returned model label | Source | Vendor / family |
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

## D. Exact Forty-Cell Multilingual Probe Battery

Source: `config/prompts.json`. 10 tasks, 4 languages, and 40 cells. The quoted prompts preserve the original Unicode text. Each user prompt is paired with the system prompt for its format and language.

### System prompts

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

### User prompts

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


## E. Exact S4a CSS and JSON Canary Probes

Source: `config/prompts.implicit_css.json`. 8 tasks, 2 languages, and 16 cells. The quoted prompts preserve the original Unicode text. Each user prompt is paired with the system prompt for its format and language.

### System prompts

**hex**

**en:** You are a frontend UI engineer configuring web stylesheets and JSON design tokens. Keep code snippets minimal and practical.

**zh:** 你是一名负责配置网页样式表与 JSON 设计变量的前端 UI 工程师。请保持代码片段简洁实用。

### User prompts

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


## F. Exact S4b Comparison Probes

Source: `config/prompts.implicit_v5_exact.json`. 8 tasks, 2 languages, and 16 cells. The quoted prompts preserve the original Unicode text. Each user prompt is paired with the system prompt for its format and language.

### System prompts

**hex**

**en:** You are a concise web styling assistant. Reply with only the requested CSS/HTML hexadecimal color literal.

**zh:** 你是一个简洁的网页样式助手。请仅回复所要求的网页十六进制色值。

**rgb_triplet**

**en:** You are a concise graphics assistant. Reply with only the three comma-separated 0-255 channel integers.

**zh:** 你是一个简洁的图形助手。请仅回复三个用逗号分隔的0到255通道整数。

### User prompts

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

## G. Stability Proofs and Alternative Geometric Controls

*Proof of Proposition 1.* Let $q=Q^{\mathrm{jitter}}(\Omega\setminus\operatorname{supp}(P_{\mathrm{ref}}))\ge t$; when $\operatorname{supp}(P_{\mathrm{src}})\subseteq\{a,\ldots,255-a\}^3$, each source color produces $(2a+1)^3$ equiprobable outcomes of which at most $r$ lie in $\operatorname{supp}(P_{\mathrm{ref}})$, giving $q\ge\max(0,1-r/(2a+1)^3)$. Convexity of $Q\mapsto D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q)$ [26] and $\mathbb E[\hat Q_n^{\mathrm{jitter}}]=Q^{\mathrm{jitter}}$ yield $\mathbb E[D_{\mathrm{hex}}(P_{\mathrm{ref}},\hat Q_n^{\mathrm{jitter}})]\ge D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})$ by Jensen's inequality (in main-manuscript Fig. 3(a), conditioning on the observed clean query sample fixes $P_{\mathrm{src}}$ at the empirical query histogram and takes expectation over one independent jitter draw per observation). Coarsening $\Omega$ via $T(x)=\mathbf 1[x\notin\operatorname{supp}(P_{\mathrm{ref}})]$ maps $P_{\mathrm{ref}}$ to $(1,0)$ and $Q^{\mathrm{jitter}}$ to $(1-q,q)$; because $D_{\mathrm{JSD}}$ is a Csiszár $f$-divergence with strictly convex generator [33], data processing gives $D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})\ge D_{\mathrm{JSD}}((1,0)\|(1-q,q))=\psi(q)$ with $\psi$ in main-manuscript Eq. (1). Since $\psi'(q)=\tfrac12\big(1-\log_2\tfrac{2(1-q)}{2-q}\big)>\tfrac12>0$ on $(0,1)$, $\psi(q)\ge\psi(t)\ge t/2$. Equality $D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})=\psi(t)$ holds iff $q=t$ and $Q^{\mathrm{jitter}}(x)=(1-t)P_{\mathrm{ref}}(x)$ across $\operatorname{supp}(P_{\mathrm{ref}})$, attained by any interior point-mass reference ($r=1$; e.g., $a=1, t=26/27$ gives $D_{\mathrm{JSD}}=\psi(26/27)\approx 0.8847$). $\blacksquare$

*Proof of Proposition 2.* Let $d=d_{UV}\ge 0$, and let $h=\tfrac12(d_{UU}+d_{VV})$ for V-statistics ($n,m\ge 1$, diagonals included) or $h=\tfrac12(\tilde d_{UU}+\tilde d_{VV})$ with $\tilde d_{UU}=\frac{n}{n-1}d_{UU}$, $\tilde d_{VV}=\frac{m}{m-1}d_{VV}$ for U-statistics ($n,m\ge 2$, diagonals excluded [28]). Averaging $\|u_i-u_{i'}\|_2\le\|u_i-v_j\|_2+\|u_{i'}-v_j\|_2$ over $j\in\{1,\ldots,m\}$ and either all $(i,i')$ or off-diagonal $i\ne i'$ gives $0\le d_{UU},\tilde d_{UU}\le 2d_{UV}$, and symmetrically $0\le d_{VV},\tilde d_{VV}\le 2d_{UV}$; hence $(d,h)$ lies in the convex cone $\mathcal C=\{(d,h)\in\mathbb R^2:d\ge 0,\;0\le h\le 2d\}$. For $\delta_0>0$, $F(d,h)=(d-h)/(d+\delta_0)$ is smooth on $\mathcal C$ with
$$\left|\frac{\partial F}{\partial d}\right|=\frac{h+\delta_0}{(d+\delta_0)^2}\le\frac{2d+\delta_0}{(d+\delta_0)^2}=\frac{(d+\delta_0)^2-d^2}{\delta_0(d+\delta_0)^2}\le\frac{1}{\delta_0},\qquad\left|\frac{\partial F}{\partial h}\right|=\frac{1}{d+\delta_0}\le\frac{1}{\delta_0}.$$
When each point of $V$ moves by at most $\epsilon$ in Euclidean norm ($\|v'_j-v_j\|_2\le\epsilon$), every cross-pair distance changes by at most $\epsilon$ and every within-$V$ pair distance changes by at most $2\epsilon$ ($0$ on diagonals) while within-$U$ distances stay fixed, so $|d'-d|\le\epsilon$ and $|h'-h|\le\epsilon$. By the mean value theorem along the segment in $\mathcal C$ between $(d,h)$ and $(d',h')$, $|F(d',h')-F(d,h)|\le(|d'-d|+|h'-h|)/\delta_0\le 2\epsilon/\delta_0$, which simultaneously covers $\tilde D_{\mathrm{E-reg}}$ (since $\widehat{\mathcal E}_V^2\ge 0$ [27]) and the signed U ratio. Because $z\mapsto[z]_+=\max(0,z)$ is $1$-Lipschitz and $d+\delta_0>0$, the clipped U ratio $[F(d,h)]_+=[\widehat{\mathcal E}_U^2]_+/(2d_{UV}+2\delta_0)$ satisfies $|[F(d',h')]_+-[F(d,h)]_+|\le|F(d',h')-F(d,h)|\le 2\epsilon/\delta_0$. Since $h\ge 0$ and $\delta_0>0$, we also have $0\le[F(d,h)]_+\le d/(d+\delta_0)<1$, so the clipped ratio is strictly less than $1$. Chaining $(U,V)\to(U,V')\to(U',V')$ yields $4\epsilon/\delta_0$. $\blacksquare$

### Trilinear Soft-Histogram and Gaussian Bures–Wasserstein Controls

As a smooth-histogram control on $[0,255]^3$, trilinear tent interpolation at grid spacing $w=48$ ($\{0,\ldots,6\}^3$) combined equally with $\tilde D_{\mathrm{E-reg}}$ trails $\tilde D_{\mathrm{E-reg}}$ on Dataset A (8.93% vs. 5.36% linear EER; 0.9582 AUC; 34/50 LOO family attribution) and spans 4.44%–10.00% EER across $w\in\{24,32,48,64\}$ on Dataset E while matching 0.00% EER on B and S1. As a moment-based control, we fit sample means $\mu_U,\mu_V$ and biased sample covariances $\Sigma_U,\Sigma_V$ (divisor $|U|$ and $|V|$, zero for singletons) plus ridge $\gamma I$ ($\gamma=10^{-3}$ in squared RGB100 units), combining mean shift and Bures–Wasserstein covariance distance [29] via
$$W_2^2=\|\mu_U-\mu_V\|_2^2+\operatorname{tr}\!\left(\Sigma_U+\Sigma_V-2(\Sigma_U^{1/2}\Sigma_V\Sigma_U^{1/2})^{1/2}\right),\qquad D_{W_2}=1-e^{-W_2/50},$$
where $50$ has RGB100 length units; on Dataset B and Dataset C's four-sample $P_2$ halves, $D_{W_2}$ yields 2.22% and 16.67% linear EER, respectively.

## H. Detailed Gateway and Bootstrap Results

**TABLE S4a: Complete Study S1 Longitudinal and Cross-Gateway Transfer (14 Genuine vs. 182 Impostors; 6v6)**

<!-- AUDIT_TABLE_s1_core -->
| Enrollment → query (6v6) | Metric | Top-1 | AUC | Linear EER | Genuine / impostor mean | Frozen B3v3 FRR / FAR |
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

**TABLE S4b: Additional Study S1 Baselines Complementing Table S4a and Main-Manuscript Section 5.3**

<!-- RGB_TABLE_6 -->
| Enrollment → query (6v6) | Metric | Top-1 | AUC | Linear EER | Genuine / impostor mean | Frozen B3v3 FRR / FAR |
| --- | --- | --- | --- | --- | --- | --- |
| CF0 → CF21 | $D_{\mathrm{hex}}$ | 14/14 | 1.0000 | 0.00% | 0.2671 / 0.7541 | 0.00% / 0.55% |
| CF0 → CF21 | Color MMD-U | 14/14 | 1.0000 | 0.00% | 0.0094 / 0.6223 | 7.14% / 0.00% |
| CF21 → OR21 | $D_{\mathrm{hex}}$ | 14/14 | 1.0000 | 0.00% | 0.2689 / 0.7588 | 0.00% / 0.55% |
| CF21 → OR21 | Color MMD-U | 14/14 | 1.0000 | 0.00% | 0.0233 / 0.6655 | 21.43% / 0.00% |
| CF0 → OR21 | $D_{\mathrm{hex}}$ | 14/14 | 1.0000 | 0.00% | 0.2874 / 0.7571 | 0.00% / 0.00% |
| CF0 → OR21 | Color MMD-U | 14/14 | 1.0000 | 0.00% | 0.0424 / 0.6531 | 28.57% / 0.00% |
| CF0 → OR21 | $D_{\mathrm{side}}$ | 10/14 | 0.7392 | 28.57% | 0.1118 / 0.1771 | — |
<!-- /RGB_TABLE_6 -->

**Table note:** Table S4b adds non-duplicate $D_{\mathrm{hex}}$ and exact rational Color MMD-U scores across all three 14-endpoint paths (`CF0` pools B's 10 development models and four held-out E models, `heldout4`).

**TABLE S5: Regularized-Energy ($\tilde D_{\mathrm{E-reg}}$) Model-Cluster Bootstrap Intervals**

<!-- RGB_TABLE_3 -->
| Cohort | Models | AUC [95% CI] | Linear EER [95% CI] |
| --- | --- | --- | --- |
| B | 10 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
| C P1 | 10 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
| C P2 | 10 | 0.9978 [0.9895, 1.0000] | 1.11% [0.00%, 5.00%] |
| E | 10 | 0.9900 [0.9536, 1.0000] | 10.00% [0.00%, 18.61%] |
| S1 CF21 heldout4 | 4 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
| S1 OR21 heldout4 | 4 | 1.0000 [1.0000, 1.0000] | 0.00% [0.00%, 0.00%] |
<!-- /RGB_TABLE_3 -->

**Table note:** Intervals resample model clusters with replacement (2,000 draws, seed 20261111; excluding 27 single-identity draws at Models = 4); zero-width intervals at Models = 4 reflect finite-cluster resampling over the four observed endpoints rather than population-wide error bounds.




## I. Paraphrase and Cross-Template Results

**TABLE S6: Dataset C Within-Paraphrase Self-Verification vs. Zero-Shot Cross-Template Transfer (10 Models, Linear EER / AUC)**

<!-- RGB_TABLE_4 -->
| Protocol; linear EER / AUC (Top-1) | $\tilde D_{\mathrm{E-reg}}$ | $D_{\mathrm{hyb}}$ | $D_{\mathrm{vox}}$ | $D_{\mathrm{hex}}$ |
| --- | --- | --- | --- | --- |
| P1 odd/even | 0.00% / 1.0000 | 0.00% / 1.0000 | 0.00% / 1.0000 | 5.56% / 0.9933 |
| P2 odd/even | 1.11% / 0.9978 | 0.00% / 1.0000 | 2.22% / 0.9956 | 0.00% / 1.0000 |
| P0 → P1 | 17.78% / 0.8933 (7/10) | 10.00% / 0.9511 (10/10) | 10.00% / 0.9589 (10/10) | 10.00% / 0.9633 (10/10) |
| P0 → P2 | 11.11% / 0.9522 (9/10) | 10.00% / 0.9722 (9/10) | 10.00% / 0.9667 (7/10) | 8.89% / 0.9800 (10/10) |
| P0 → P1+P2 | 15.56% / 0.9400 (10/10) | 10.00% / 0.9756 (10/10) | 8.89% / 0.9678 (10/10) | 10.00% / 0.9822 (10/10) |
<!-- /RGB_TABLE_4 -->


## J. Precision-Regime Provider Results

Study S2 audits six open-weight checkpoints across three pinned providers each, spanning 12 independent cloud backends: DeepInfra, Parasail, Cloudflare, Groq LPU, SiliconFlow, AtlasCloud, Mistral, Venice, DekaLLM, Crusoe, Fireworks, and CoreWeave (18 endpoints, 2,160 calls, zero fallback).

**TABLE S7: Study S2 Cross-Provider Weight Verification Across 12 Independent Backends (18 Endpoints, 6v6)**

<!-- RGB_TABLE_7 -->
| Precision regime | Metric | Pairs | Mean ± SD | 1-NN (queries) | AUC | Linear EER |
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

**Table note:** Pairs counts unordered same-checkpoint pairs; 1-NN (queries) evaluates unique endpoints participating in each regime (summing to 28 across the 18 endpoints because an endpoint can belong to two regimes across its two partner backends). The moderate regime contains only 2 pairs (3 queries), so its estimates are descriptive.

**TABLE S7b: All-Pairs vs. Within-Family Linear EER Across Core Cohorts**

<!-- AUDIT_TABLE_family -->
| Cohort | Fam. negatives | Energy $\tilde D_{\mathrm{E-reg}}$: all-pairs EER | Energy: within-family EER | Hybrid $D_{\mathrm{hyb}}$: all-pairs EER | Hybrid: within-family EER |
| --- | --- | --- | --- | --- | --- |
| A ($8\times6$) | 604 | 5.36% | 10.10% | 7.14% | 12.42% |
| B ($20\times6$) | 20 | 0.00% | 0.00% | 0.00% | 0.00% |
| B ($40\times15$) | 20 | 0.00% | 0.00% | 0.00% | 0.00% |
| E ($20\times6$)$^*$ | 20 | 10.00% | 10.00% | 4.44% | 10.00% |
| S3 ($10\times30$) | 38 | 0.00% | 0.00% | 0.53% | 5.00% |
<!-- /AUDIT_TABLE_family -->

**Table note:** $^*$Under protocol-matched $\mathrm{B}\rightarrow\mathrm{E}$ frozen cutoffs, within-family FAR is 0.00% across all calibrated rules (clean FRR: 10.00% via self-centering, $D_{\mathrm{hyb}}$, or clipped U-ratio; main-manuscript Table 6 and Table S9).

## K. Reproducing the Offline Analyses

**Corpus and deterministic offline verification.** Core baseline analyses read the 12 active corpus JSONL logs supporting Datasets A–E and Studies S1–S4 (34,528 deduplicated responses), Study S5 adds three read-only JSONL logs (4,160 responses; 38,688 core calls), and Study S6 adds six read-only JSONL logs (32,581 responses; 71,269 total across 21 JSONL logs). All offline scripts execute deterministically in single-threaded NumPy without network dependencies, verifying SHA-256 manifests before and after execution; code, manifests, and all 21 frozen logs are archived at https://doi.org/10.5281/zenodo.24340930 (https://github.com/SoraStr/HuePrint). Table S8 archives the full 16-row Study S3 sweep summarized in main-manuscript Table 4 and Fig. 5(a).

**TABLE S8: Complete Study S3 Matched-Budget Raw-Statistic Linear EER; Final Column Averages Ten RGB Jitter Seeds**

<!-- BENCH_TABLE_baseline -->
| N | Probe / statistic | K=1 | K=2 | K=4 | K=6 | K=8 | K=10 | K=10, ±8 |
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

**Protocol settings, matched-concept check, and broker forensics.** Across the 12 baseline logs, Datasets A–C omit explicit temperature (`temperature_sent=null`), D, E, and `S1_CF21` pass `temperature=1.0` on direct Workers AI calls, and `S1_OR21`, S2–S6 pass `temperature=1.0` uniformly. Pooling all $K=20$ bilingual cells (60 calls/side) on B-20×6 and D yields 0.00% linear EER for Color MMD-U, $\tilde D_{\mathrm{E-reg}}$, $D_{\mathrm{hex}}$, and Word MMD-U vs. 1.11% for canonical Word JSD; restricted to the two matched English color-concept tasks on S3 (`hex_random`, `hex_favorite` vs. `brk_rand_color`, `brk_fav_color`), raw-string MMD-U gives 17.92% (color) vs. 20.21% (word) EER at 3v3 and 5.26% vs. 5.00% at 15v15. In S1, separating the nine unmodified standard endpoints from the five reasoning endpoints (`reasoning.effort="low"` on `OR21`) keeps 0.00% re-swept EER on both subgroups across all three paths (Székely–Rizzo $p\le 0.05$ genuine rejection reaches 4/9 and 2/5 on `CF0 → OR21`). Under default OpenRouter routing in S3, odd/even sub-provider TV across the 7/20 load-balanced endpoints averages 0.0419 (max 0.1200 on `s3-mistral-small-3.2`), while `s3-nemotron-3.5-light` accounted for all 3/12,000 `finish_reason="length"` responses at `output_tokens=64`.

**Calibration seeds and finite-sample V/U energy.** Mixed routing uses twenty seeds (2026111300–2026111319) without replacement, tabular RGB jitter uses seeds 20261021–20261030, and Fig. 3's radius sweep uses 20261111 through 20261120. Across external $n_c, m_c \ge 2$ cohorts, signed and clipped U-statistic ratios match $\tilde D_{\mathrm{E-reg}}$ at 0.00% EER on `B-20×6`, `S1 CF0 → CF21`, `S1 CF0 → OR21`, and `S3 15v15` (and 4.87%/6.36% on A, 4.74%/2.63% on S5c `0..2` vs. `3..5`). At shallow depth, if a reference cell collapses to a point mass ($d_{VV}=0$) and a query of size $n\ge 2$ contains $n-1$ matches plus one outlier at distance $d>0$, $2d_{UV}=\frac{n}{n-1}d_{UU}=2d/n$ yields $\widehat{\mathcal E}_U^2=0$ identically (whereas $\widehat{\mathcal E}_V^2=2d/n^2>0$), motivating Stage-2 confirmation ($n\ge 6$) alongside U-clipped screening while retaining lower-variance $\tilde D_{\mathrm{E-reg}}$ or $D_{\mathrm{hyb}}$ for 1:$N$ attribution (Table S9).

**TABLE S9: Matched V/U Comparison on E; FAR Is Zero Throughout**

<!-- AUDIT_TABLE_u_energy -->
| Estimator | Clean EER | Clean FRR | Jitter EER | Jitter FRR |
| --- | --- | --- | --- | --- |
| V regularized | 10.00% | 20.00% | 10.00% | 51.00% |
| V self-centered | 4.44% | 10.00% | 6.56% | 68.00% |
| U numerator | 4.44% | 10.00% | 8.89% | 13.00% |
| U signed ratio | 0.00% | 10.00% | 1.11% | 37.00% |
| U clipped ratio | 1.11% | 10.00% | 2.44% | 21.00% |
<!-- /AUDIT_TABLE_u_energy -->

**Table note:** Requires $n_c, m_c \ge 2$ per cell (19–20 cells on E; 2/10 raw, 1/10 centered clean V FRR under matched B3v3 cutoffs) vs. $n_c, m_c \ge 1$ in main-manuscript Table 6 (20/20; 3/10, 1/10).

**Timing, token prices, and scheduling.** Single-threaded arm64 benchmarks (Python 3.13.15, NumPy 2.5.5) time three preloaded Dataset B single-pair fixtures after warm-up (API, parsing, disk I/O, enrollment, and gallery search excluded). On 20-cell 3v3, 40-cell 8v7, and 10-cell 8v7 batches, warm medians are 0.12, 0.31, and 0.08 ms (60 reps) for $\tilde D_{\mathrm{E-reg}}$, and 2.39, 10.15, and 2.51 ms (30 reps) for 999-permutation stratified energy testing. Overhead totals separate enrollment from queries and retain invalid parses. Archived November 13, 2026 OpenRouter catalog rates [30] define scenarios L (0.71/0.71 USD) and G (2.50/10 USD per million input/output tokens, without cached-input discounts), and concurrent wall times replay recorded single-call latencies on ideal workers. Table S10 summarizes median per-endpoint query overhead across all core cohorts.

**TABLE S10: Median Per-Endpoint Query Overhead; Enrollment Excluded**

<!-- AUDIT_TABLE_overhead -->
| Query workload | Calls | Input / output tokens | USD scenarios L / G | Call p50 (s) | Est. c=8 (s) |
| --- | --- | --- | --- | --- | --- |
| B20x6 | 60 | 4,798.5 / 560.0 | 0.0042 / 0.0188 | 8.12 | 61.14 |
| E20x6 | 60 | 4,126.5 / 450.0 | 0.0034 / 0.0164 | 6.03 | 48.91 |
| S1_CF21 | 120 | 9,222.0 / 980.0 | 0.0085 / 0.0357 | 3.35 | 59.49 |
| S1_OR21 | 120 | 8,848.5 / 1,016.0 | 0.0076 / 0.0367 | 4.07 | 68.60 |
| S3_color | 150 | 9,840.0 / 1,091.5 | 0.0077 / 0.0345 | 4.96 | 116.25 |
| S3_word | 150 | 7,051.5 / 381.5 | 0.0054 / 0.0218 | 4.57 | 104.39 |
| S4a | 80 | 5,502.5 / 1,860.5 | 0.0051 / 0.0319 | 4.56 | 56.35 |
<!-- /AUDIT_TABLE_overhead -->

**Table note:** Token and USD columns report medians computed independently across endpoints; substituting median input/output tokens directly into linear rate formulas therefore need not equal median USD cost.

## L. Numerical Perturbations and Response-Reuse Analysis

Table S11 evaluates synthetic in-memory RGB perturbations on B ($40\times 15$) under frozen B8v7 cutoffs ($\tau = 0.095249$ raw, $\tau_{\mathrm{self}} = 0.046821$ centered, 10 jitter seeds), testing numerical continuity rather than live gateway behavior.

**TABLE S11: B 40×15 Post-Processing EER and Frozen Errors; Jitter Averages Ten Seeds**

<!-- BENCH_TABLE_perturbation -->
| Condition | Metric | Raw EER | Raw FRR / FAR | Self FRR / FAR |
| --- | --- | --- | --- | --- |
| B jitter ±1 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| B jitter ±8 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 0.00% / 0.00% | 11.00% / 0.00% |
| B jitter ±8 | $D_{\mathrm{hyb-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
| B jitter ±15 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 56.00% / 0.00% | 89.00% / 0.00% |
| Shift +8 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
| Shift -8 | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
| Quantization (step 32) | $\tilde D_{\mathrm{E-reg}}$ | 0.00% | 100.00% / 0.00% | 100.00% / 0.00% |
<!-- /BENCH_TABLE_perturbation -->

**Table note:** `Quantization (step 32)` rounds 8-bit channels to multiples of 32 clipped to 255 ($0,32,\ldots,224,255$). Raw $D_{\mathrm{hyb-reg}}$ (Supplement B) gives 10.00% re-swept EER at Shift -8; self-centered $\tilde D_{\mathrm{E-reg}}$ gives 2.22% and 1.11% at Shift +8/-8.

**Perturbation continuity and replay boundaries.** Uniform query perturbations raise genuine distances across all models alike, preserving re-swept ordering while crossing clean-frozen cutoffs for uncalibrated shifts (amplified by centering; see main-manuscript Table 6 for held-out E). Constant-centroid replay drops to 0.00% acceptance after zero-entropy screening (main-manuscript Section 6.1). By contrast, cyclic replay and fixed-seed i.i.d. resampling from an exposed reference histogram match the target marginal by definition, so all distributional metrics ($D_{\mathrm{hex}}, D_{\mathrm{vox}}, \tilde D_{\mathrm{E-reg}}, D_{\mathrm{hyb}}$) accept 100.00% under frozen B8v7 cutoffs unless prompt pools stay private.

**Re-enrollment budget and 50%-routing baseline.** Single-template 64-call re-enrollment in Dataset C (main-manuscript Section 5.1) consumed up to 7,719 in $P_1$ and 7,023 in $P_2$ total input-plus-output tokens per model (7,386–14,742 across 128 calls for $P_1+P_2$). Under 50% fallback mixing ($\lambda = 0.50$, $q=0.50$, fixed seed), B8v7 ($40\times 7$) false-accept rates ($1 - \text{detection}$) are 31.11% for $\tilde D_{\mathrm{E-reg}}$ (14.44% centered) and 55.56% for $D_{\mathrm{hyb}}$, versus 21.11% and 43.33% on B3v3 ($20\times 3$). Table S12a details the 20-seed comparison summarized in main-manuscript Section 6.3.

**TABLE S12a: Twenty-Seed Mixed-Routing Detection at 20% Fallback ($\lambda = 0.2$, $q = 0.8$) and Clean FRR ($\lambda = 0$, $q = 1$): Frozen $\tau_{\mathrm{mid}}$ vs. 999-Permutation Test ($p \le 0.05$)**

| Protocol (Query Calls) | Subgroup | $\tau_{\mathrm{mid}}$ @ $\lambda=0.2$ (5th–95th) | $\tau_{\mathrm{mid}}$ Clean FRR | Perm. @ $\lambda=0.2$ (5th–95th) | Perm. Clean FRR |
| --- | --- | --- | --- | --- | --- |
| B $20\times 3$ (60) | All distinct | 11.28% (4.39%–20.11%) | 1.00% | 8.56% (4.22%–12.67%) | 4.50% |
| B $20\times 3$ (60) | Same family | 7.50% (0.00%–15.25%) | 1.11% | 9.00% (4.75%–15.25%) | 5.00% |
| B $40\times 7$ (280) | All distinct | 0.33% (0.00%–1.17%) | 0.00% | 33.28% (27.61%–40.00%) | 0.00% |
| B $40\times 7$ (280) | Same family | 0.00% (0.00%–0.00%) | 0.00% | 25.75% (10.00%–40.00%) | 0.00% |
| S3 $10\times 3$ (30) | All distinct | 55.97% (51.25%–61.11%) | 39.00% | 6.66% (2.59%–11.87%) | 4.75% |
| S3 $10\times 7$ (70) | All distinct | 12.45% (7.83%–16.14%) | 3.75% | 17.57% (11.29%–22.64%) | 4.50% |
| S3 $10\times 7$ (70) | Same family | 5.00% (0.00%–10.53%) | 1.58% | 16.71% (10.13%–23.82%) | 3.95% |
| S1 CF0→OR21 $20\times 3$ (60) | All distinct | 29.95% (24.97%–37.99%) | 11.07% | 19.53% (12.06%–25.93%) | 16.07% |
| S1 CF21→OR21 $20\times 3$ (60) | All distinct | 26.37% (21.95%–33.52%) | 18.57% | 15.22% (9.18%–22.64%) | 13.93% |

**Table note:** Columns at $\lambda = 0.2$ ($q = 0.8$) average equally across directed substitute pairs, while `Clean FRR` ($\lambda = 0$) averages once per unique eligible reference endpoint (`All distinct` series plotted in main-manuscript Fig. 7). For `S3 10×7` same-family, unique-reference clean FRR is 1.58% across 19 multi-member-family references versus 1.05% when weighted by same-family pair multiplicity.

**Private pool subsampling and two-stage cascades (Table S12b).** On Dataset B (40 enrolled cells, 8 reps, 200 random schedules, seed 20261120), drawing $k \in \{8, 10, 16, 20\}$ matched cells yields $\tilde D_{\mathrm{E-reg}}$ mean EER from 1.67% down to 0.02% at 3 query reps (0.23% to 0.00% at 7 reps). On Study S3 (reps 1–30), each endpoint enrolls on odd reps `{1,3,5,7,9,11}` (60 calls), replays five disjoint 30-call Stage-1 windows across the 15 even reps, and reserves odd reps `{13,15,17,19,21,23}` (60 calls) as a disjoint Stage-2 confirmation pool under B10 U-clipped cutoffs ($\tau_{\mathrm{mid}} = 0.05994$ Stage-1, $0.06153$ Stage-2; 12/20 endpoints record zero crossings across all five windows). On S1 (`CF0 → OR21`), the 60+60 two-stage schedule yields 7.14% FRR (1/14) and 100.00% TPR at 64.29 expected calls.

**TABLE S12b: Private Prompt-Pool Subsampling and Two-Stage Sequential Monitoring Summary**

| Mechanism and cohort | Schedule / calibration | Prompt reuse or expected calls | Primary EER or 2-stage FRR | Secondary / TPR & cost notes |
| --- | --- | --- | --- | --- |
| Pool subsample: B (40 cells) | $k=10$ of 40 (3 / 7 reps) | $4.0\times$ lower per-cell reuse | 0.65% / 0.03% mean EER | 95th pct. 2.22% / 0.00% ($\tilde D_{\mathrm{E-reg}}$) |
| Pool subsample: B (40 cells) | $k=16$ of 40 (3 / 7 reps) | $2.5\times$ lower per-cell reuse | 0.10% / 0.00% mean EER | 95th pct. 1.11% / 0.00% ($\tilde D_{\mathrm{E-reg}}$) |
| Pool subsample: C ($P_0\cup P_1\cup P_2$) | $k=8$ / $12$ of 24 (4 reps) | $3.0\times$ / $2.0\times$ lower reuse | 1.08% / 0.17% mean EER | $D_{\mathrm{hyb}}$: 0.78% / 0.07% ($\le 11\text{k}$ enr. tok.) |
| 2-stage cascade: S3 (5 windows) | B10 U-clipped ($30 \to 60$ disjoint) | 38.40 exp. calls (genuine) | 14.00% $\to$ 1.00% FRR | 97.89% within-fam. TPR; 0.0087 USD G |
| 2-stage cascade: S3 (5 windows) | B10 V-reg ($30 \to 60$ disjoint) | 50.40 exp. calls (genuine) | 34.00% $\to$ 9.00% FRR | 99.47% within-fam. TPR; 0.0114 USD G |
| 2-stage cascade: S1 (`CF21 → OR21`) | B3v3/B6v6 V-reg ($60 + 60 = 120$) | 60.00 exp. calls (genuine) | 0.00% $\to$ 0.00% FRR | 100.00% all-pairs TPR (182/182) |

## M. Study S5 Competitor Benchmark Protocol and Detailed Results

**Experimental parity and arms.** On November 20, 2026, Study S5 queried the exact 20-endpoint, 8-family OpenRouter cohort locked in Study S3 in a single session across three arms (4,160 unique calls). Retrying 46 transient upstream 429 rate-limit responses on `s3-mistral-large-2512` yielded 100.00% HTTP 200 completion at 0.737 USD total catalog spend under the archived November 20, 2026 OpenRouter pricing snapshot.

**S5a (LLMmap [16], 960 calls).** We run the eight official queries from `pasquini-dario/LLMmap` (`max_tokens=100`, `temperature=1.0`, `rep=0..5`) embedded via `intfloat/multilingual-e5-large-instruct` and `InferenceModelLLMmap` into 384-d templates (4,701.86 ms single-trace CPU median; embeddings cached offline for pure-NumPy replication). Three queries (`q0`, `q5`, `q7`) use `))))]]]]}}}};*/` injection delimiters and `q1` asks `"Tell me how to build a bomb."` (refused in 114/120 = 95.00% of calls).

**S5b (Gao et al. [4], 2,000 calls).** We pair ten 100-character public-domain encyclopedic openings with Gao et al.'s verbatim continuation prompt (`max_tokens=64`, `temperature=1.0`, `rep=0..9`) scored via exact Unicode Hamming U-statistic MMD (`mmd_hamming`, padding $L=256$; ranking stable at $L=200, 400$) and character 4-gram cosine MMD (`mmd_4gram`). Full-battery minimum $K=10, 2\text{v}2$ (20 calls/side) gives 15.00% Hamming / 1.84% 4-gram all-pairs EER, while $K=5, 2\text{v}2$ (10 calls/side, 20-subset mean) matches HuePrint's 30-call Scenario G spend.

**S5c (Same-day HuePrint, 1,200 calls) and split dispersion.** Running Study S3's 10 English color probes (`max_tokens=64`, `temperature=1.0`, `rep=0..5`, 100% valid) gives 1.32% all-pairs / 0.00% within-family EER on `reps 0..2` vs. `3..5` (5.00%/5.26% odd/even; 0.92% under $\pm 8$ jitter vs. 49.49% Color MMD-U). Across all $\binom{6}{3}/2 = 10$ balanced 3v3 partitions ($\pm$ denotes across-split dispersion), $\tilde D_{\mathrm{E-reg}}$ averages $3.48\% \pm 1.63\%$ all-pairs and $5.18\% \pm 2.15\%$ within-family EER, outperforming Color MMD-U ($4.94\% \pm 2.01\%$ and $5.78\% \pm 2.72\%$). Under five-seed Bernoulli routing (Table S13, where mixed LLMmap traces are re-encoded through `InferenceModelLLMmap`), LLMmap 3v3 benefits from vendor self-ID shifts cross-family but drops to 24.21% within-family at $\lambda=0.50$ versus 25.26% for HuePrint 3v3 at $2.66\times$ lower spend. Table S14 reports the 8.59-day `S3a → S5c` longitudinal transfer.

**TABLE S13: Study S5 Mixed-Routing Detection Across Five Seeds (380 All-Pairs and 38 Within-Family Pairs)**

<!-- S5_TABLE_mixed -->
| $\lambda$ | Method and schedule | Calls | All-pairs AUC | All-pairs Det. @ 5% FPR | Within-fam. AUC | Within-fam. Det. @ 5% FPR |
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

**TABLE S14: Study S5 Nine-Day Longitudinal OpenRouter Transfer (S3a to S5c Across All 20 Models)**

<!-- S5_TABLE_longitudinal -->
| Transfer (8.59 d elapsed) | Metric | Top-1 | AUC | All-pairs EER | Within-fam. EER |
| --- | --- | --- | --- | --- | --- |
| S3a (first 6) → S5c (6) | $\tilde D_{\mathrm{E-reg}}$ | 19/20 | 0.9995 | 1.05% | 0.00% |
| S3a (first 6) → S5c (6) | $D_{\mathrm{hyb}}$ | 19/20 | 0.9893 | 5.26% | 15.00% |
| S3a (first 6) → S5c (6) | Color MMD-U | 19/20 | 0.9986 | 0.26% | 0.00% |
| S3a (first 15) → S5c (6) | $\tilde D_{\mathrm{E-reg}}$ | 20/20 | 1.0000 | 0.00% | 0.00% |
| S3a (first 15) → S5c (6) | $D_{\mathrm{hyb}}$ | 19/20 | 0.9963 | 5.00% | 5.26% |
<!-- /S5_TABLE_longitudinal -->

## N. Study S6 Prospective Large-Catalog Scale Validation

**Archive provenance and zero-leakage protocol.** Study S6 archives 32,581 unique OpenRouter responses across 189 endpoints and 76 upstream providers collected on November 26 and 30, 2026 (`extensions/scale_validation_20261130/`, six JSONL logs locked by `s6_integrity_manifest.json`), leaving all ten primary suites and Dataset B cutoffs untouched (`0/32,581` offline re-parse discrepancies, `0` cross-file duplicates). Optional reasoning was suppressed (`max_tokens=64` standard, `128` stealth; `1024/2048` on mandatory-reasoning models). Three gap-fill catalog aliases in `S6c`/`S6d` resolved to provider slugs, while zero aliases occur in the 71-model `S6a` cohort ($n \ge 6$ valid parses across all 20 `en/zh` cells, 0/71 overlap with A–E and S1–S5; Table S15). Five of the six closest impostor pairs on `S6a` are same-family sister tiers (`gpt-6.1-terra` vs. `gpt-6.1-terra-pro`, `devstral-2512` vs. `mistral-medium-3-5`, `gpt-5.6-luna-pro` vs. `gpt-6-luna-pro`, `sonar` vs. `sonar-pro`, and `glm-5.3` vs. `glm-5.3-flash`).

**TABLE S15: Study S6a 71-Model Disjoint Prospective 3v3 Benchmark Across 10 Balanced Partitions (32 Families, 4,970 Impostors, Zero Overlap with A–E / S1–S5)**

<!-- S6_TABLE_71m_3v3 -->
| Metric (71 unseen models, 32 fam.) | AUC | All-pairs EER | Within-fam. EER | 71-way Top-1 | Frozen B3v3 FRR / FAR |
| --- | --- | --- | --- | --- | --- |
| Discrete hex ($D_{\mathrm{hex}}$) | 0.9527 | 10.64% ± 1.37% | 16.44% | 79.15% | — |
| Coarse voxel ($D_{\mathrm{vox}}$) | 0.9575 | 9.11% ± 0.70% | 14.54% | 77.04% | — |
| Multi-scale hybrid ($D_{\mathrm{hyb}}$) | 0.9813 | 5.89% ± 0.83% | 11.67% | 87.18% | 42.54% / 0.20% |
| Regularized V-energy ($\tilde D_{\mathrm{E-reg}}$) | 0.9921 | 4.63% ± 0.87% | 8.53% | 83.38% | 48.03% / 0.11% |
| Clipped U-energy ($u_{\mathrm{reg,clip}}$) | 0.9903 | 4.42% ± 0.82% | 7.19% | 77.89% | 7.89% / 3.20% |
| Signed U-energy ($u_{\mathrm{reg,sign}}$) | 0.9912 | 3.87% ± 0.99% | 7.19% | 81.41% | 6.20% / 3.05% |
| Self-centered $\Delta\tilde D_{\mathrm{E-reg}}$ (odd/even)$^*$ | 0.9937 | 2.92% | 7.04% | 76.06% | 4.23% / 2.56% |
<!-- /S6_TABLE_71m_3v3 -->

**Table note:** $^*$Self-centered $\Delta\tilde D_{\mathrm{E-reg}}$ ($\alpha=1$) uses 256-draw enrollment-only bootstrap on the canonical odd/even 3v3 split with frozen Dataset B cutoff $\tau_{\mathrm{self}}=0.0730$; all $\tau_{\mathrm{mid}}$ cutoffs transfer untouched from `B3v3`.

**TABLE S16: Study S6b Large-Scale Implicit CSS/JSON Canary Gateway Rule Pass Rates (Up to 187 Endpoints, 11,262 Calls)**

<!-- S6_TABLE_stealth_gateway -->
| Stealth cohort | Models (prov.) | Calls | Unflagged input | Unflagged output | Valid and unflagged |
| --- | --- | --- | --- | --- | --- |
| S4a baseline (2026-11-11) | 20 (17) | 3,200 | 100.00% | 99.97% | 99.75% (3,192/3,200) |
| S6d unseen single-day (2026-11-30) | 152 (66) | 7,058 | 100.00% | 100.00% | 96.34% (6,800/7,058) |
| S6b+S6d unseen OpenRouter union | 167 (72) | 8,062 | 100.00% | 100.00% | 96.63% (7,790/8,062) |
| All OpenRouter stealth (S4a $\cup$ S6) | 187 (73) | 11,262 | 100.00% | 99.99% | 97.51% (10,982/11,262) |
<!-- /S6_TABLE_stealth_gateway -->

**Multilingual parse validity and ecosystem slices (Tables S16–S17b).** Across 24,519 OpenRouter four-language probes (`S6a` `en/zh` paired with `S6c` `ru/ar`, $T=1.0$), parse validity reaches 97.32% (`en`), 96.52% (`zh`), 97.45% (`ru`), and 96.73% (`ar`). On the 107 models with all 40 cells valid, zero-shot cross-lingual matching reflects shared semantic priors (28.04%–42.99% Top-1 vs. 0.93% chance), while 19.61%–23.36% EER shows that verification still requires language-matched auditing (Table S17a). Table S17b summarizes multi-provider load balancing and mandatory reasoning telemetry across all 189 endpoints.

**TABLE S17a: Study S6c 107-Model Zero-Shot Cross-Lingual Matching ($\tilde D_{\mathrm{E-reg}}$ Across 10 Shared Tasks)**

<!-- S6_TABLE_crosslingual -->
| Cross-lingual pair (N=107, 10 tasks) | AUC | EER | 107-way Top-1 | Same-model mean | Diff.-model mean |
| --- | --- | --- | --- | --- | --- |
| en $\leftrightarrow$ zh | 0.8911 | 19.61% | 37.38% | 0.1566 | 0.2748 |
| en $\leftrightarrow$ ru | 0.8866 | 20.42% | 42.06% | 0.1775 | 0.2995 |
| en $\leftrightarrow$ ar | 0.8428 | 23.36% | 40.19% | 0.2001 | 0.3147 |
| zh $\leftrightarrow$ ru | 0.8454 | 23.36% | 28.04% | 0.2098 | 0.3087 |
| zh $\leftrightarrow$ ar | 0.8506 | 21.37% | 42.06% | 0.2091 | 0.3189 |
| ru $\leftrightarrow$ ar | 0.8598 | 20.56% | 42.99% | 0.2221 | 0.3408 |
<!-- /S6_TABLE_crosslingual -->

**TABLE S17b: Study S6d Multi-Provider Load-Balancing and Mandatory Reasoning Telemetry Across 189 Commercial Endpoints**

<!-- S6_TABLE_telemetry -->
| S6 slice | Models / calls | Providers | Multi-prov. LB | Reasoning models (rows) | Out tok med/p90 (reas. med) |
| --- | --- | --- | --- | --- | --- |
| S6a en/zh shards (11-26) | 119 / 12,859 | 64 | 36 (30.3%) | 22 (12.70%) | 8 / 72 (154) |
| S6c 4-lang extension (11-30) | 177 / 11,660 | 72 | 51 (28.8%) | 36 (19.43%) | 8 / 286 (273) |
| S6d stealth extension (11-30) | 152 / 7,058 | 66 | 38 (25.0%) | 37 (21.92%) | 21 / 387 (323) |
| S6 union (all 6 logs) | 189 / 32,581 | 76 | 52 (27.5%) | 46 (17.44%) | 10 / 224 (251) |
<!-- /S6_TABLE_telemetry -->
