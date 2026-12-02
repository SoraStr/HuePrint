# Talk Is Cheap, Show Me Your Colors: Low-Budget Consistency Auditing for Aggregated LLM Services

**Abstract**—Organizations routing workloads through aggregated large language model (LLM) brokers rely on declared model identifiers while serving backends remain hidden. We present HuePrint, a black-box framework that audits brokered endpoint consistency without weights or token probabilities. HuePrint elicits compact color codes and compares responses in RGB space via regularized energy, zero-bootstrap U-statistic ratios, and hybrid scoring, so nearby colors induce small geometric distances. We evaluate 71,269 cloud responses across ten core suites (38,688 calls) and a 189-endpoint catalog study across 76 providers (32,581 calls). HuePrint lowers 30-call/side equal error rates (EERs) over word baselines from 6.25–8.04 to 3.49–5.00 percent on 20 locked endpoints and reaches 0.00 percent at 150 calls/side. On those endpoints, it averages 5.18 percent within-family EER versus 10.53–34.39 percent for LLMmap and 11.09–19.47 percent for equal-cost continuation kernels; unlike LLMmap, it avoids safety-triggering probes and runs over 15,000 times faster locally. Hybrid scoring reduces cross-provider EER to 5.93 percent, clipped U-ratios hold 7.89 percent frozen-threshold false rejection across 71 unseen models, and two-stage confirmation drops false alerts from 14 to 1 across 100 same-label windows under one cent.

**Index Terms**—Services computing, model-as-a-service, service-level monitoring, API brokerage, behavioral consistency, energy statistics.

---

<!-- USER_LITERAL:introduction -->
```latex
\section{Introduction}
\label{sec:introduction}

\IEEEPARstart{A}{pplications} that access large language models (LLMs)
through an aggregation service specify a model identifier, while the
service selects the backend that handles each request~\cite{ref1,ref2,ref3}. When a
service-level agreement (SLA) commits the provider to a fixed model
checkpoint, how can a client check that commitment using only the API?
Availability, latency, and billing records describe how the service
operates, but they provide little direct evidence about which model
produced a response~\cite{ref4,ref5,ref6}. A further difficulty is that changes in gateway
prompts or output formatting can alter the responses observed by the
client even when the checkpoint stays the same.

We introduce HuePrint, a low-budget method for monitoring the
behavioral consistency of brokered LLM endpoints. HuePrint uses short
multilingual prompts to elicit colors as hexadecimal codes or decimal
RGB triplets. Color responses have a useful property under a tight
query budget: two samples can contain different codes yet occupy
nearby regions of RGB space. HuePrint uses these distances to compare
new responses with a reference profile collected from a trusted
endpoint. If the initial score crosses a preset threshold, the monitor
collects a second batch of responses before flagging the endpoint for
investigation.

Two design principles govern HuePrint's sample efficiency and drift resilience. First, self-delimiting color coordinates combine three-channel continuous support with semantic palette priors. Unlike single-word probes~\cite{ref7}, hex and RGB literals avoid discrete vocabulary collisions and survive mid-thought truncation when pre-answer reasoning leaks past answer-only directives. Second, regularized RGB energy ($\Dereg{}$), zero-bootstrap U-statistic ratios, and multi-scale hybrid scoring ($\Dhyb{}$) measure continuous neighborhood proximity rather than exact string agreement. These estimators absorb benign gateway wrapper edits, cross-host serving differences, and high-entropy long-tail dispersion where strict distribution-equality tests~\cite{ref4} over-reject unchanged checkpoints.

This paper makes three contributions:
\begin{itemize}
    \item \textbf{End-to-end Model-as-a-Service (MaaS) consistency protocol:} We formulate versioned audit contracts that link reference enrollment, private prompt-pool subsampling, frozen threshold calibration, two-stage sequential verification, and authorized reference refresh. We validate the lifecycle on 71,269 live cloud responses across 10 core suites (38,688 calls) and a 189-endpoint commercial catalog study (32,581 calls).
    \item \textbf{Perturbation and finite-sample estimator analysis:} We derive discrete Jensen--Shannon divergence (JSD) support-escape bounds alongside unified Lipschitz stability bounds for both V- and U-statistic regularized energy ratios. This analysis motivates using zero-bootstrap clipped U-ratios for frozen 1:1 verification and lower-variance estimators for 1:$N$ gallery attribution.
    \item \textbf{Operational, competitor, and catalog-scale validation:} Across 56 census endpoints, 12 pinned backends, 20 locked competitor-parity models, and 71 unseen commercial models, we evaluate HuePrint against open-set LLMmap and long-form equality tests under mixed fallback routing, stealth CSS/JSON canaries, and sub-cent screening budgets.
\end{itemize}
```
<!-- /USER_LITERAL:introduction -->

## 2. Related Work and Service Model

<!-- USER_LITERAL:related_work_first_two -->
```latex
\subsection{Cloud Service Assurance and LLM Brokerage}
\textbf{SLA governance and brokered routing.} FrugalGPT~\cite{ref1} and RouteLLM~\cite{ref2} optimize provider-side cost--quality tradeoffs via model cascades and learned routers, while QoS-aware LLM brokering~\cite{ref3} couples SLA-constrained routing with CUSUM drift tracking. In multi-tenant brokerage, however, consumers cannot observe provider dispatch tables and need low-budget active probing (canary testing) to verify pinned-checkpoint SLAs against silent tier substitutions.

\textbf{Service testing and sequential drift monitoring.} Cloud API assurance covers LLM-guided REST API fuzzing (RESTLess~\cite{ref8}), multi-modal microservice anomaly detection (UAC-AD~\cite{ref9}), and concept-drift-triggered edge rejuvenation~\cite{ref10}. White-box telemetry and fuzzers inspect host metrics or schema faults; HuePrint audits black-box completion distributions to separate benign drift from backend swaps.
```
<!-- /USER_LITERAL:related_work_first_two -->

**Model fingerprinting and black-box API auditing.** Provider-side watermarks, instructional backdoors, and IP ownership fingerprints [11]–[13] require model-owner cooperation to resolve theft disputes and cannot audit third-party cloud endpoints from the outside. Passive text attribution [14], [15] instead inspects natural generations, but reliable separation requires long multi-sentence outputs. Active neural fingerprinters such as LLMmap [16] and TRAP [17] query an endpoint with roughly eight multi-token prompts. Although LLMmap supports open-set matching through a 560M-parameter text encoder, unseen checkpoints still require live enrollment, and half of its queries rely on prompt-injection delimiters or safety-refusal triggers that trip gateway guardrails. Recent endpoint monitors trade off query cost against deployment constraints: Leshin et al. [18] compute summed energy distance over neural response embeddings with sequential permutation tests, whereas Chauvin et al. [19] (B3IT) detect exact single-token flips at $T=0$ only after spending thousands of discovery queries per endpoint to locate border inputs.

**Distribution equality and compact output priors.** Gao et al. [4] test black-box distribution equality on long continuations via Hamming and $k$-spectrum string kernels, Cai et al. [5] analyze substitution auditing alongside adaptive routing and hardware enclaves, and Zhu et al. [6] require white-box reference token probabilities. Because LLMs exhibit strong, model-specific biases over open choice spaces [20], [21] despite shared pre-training correlations [22], [23], compact preference prompts offer a lightweight alternative. Bruckner [7] scores 40 unanchored single-word prompts across four languages, including color names, using discrete JSD (7.3% EER across 165 models) under disabled thinking and 1–2-token caps. In practice, however, `no-think` flags and answer-only directives often fail to suppress pre-answer reasoning [24]. Tight token caps then cut off responses mid-thought, residual preambles blur unanchored word extraction, and discrete JSD assigns zero similarity whenever outputs shift to adjacent synonyms. HuePrint instead elicits self-delimiting `#RRGGBB` and RGB literals under modest completion caps and maps them directly into $[0,100]^3$ at $T=1.0$ without a neural encoder or border-input search (Table 1).

**TABLE 1: Comparison of Black-Box LLM Auditing Methods**

| Method | Access / ref. | Probe type | Query budget | Drift / perturb. | Guardrail / CPU |
| --- | --- | --- | --- | --- | --- |
| Gao et al. [4] | Text only; paired | Long continuations | 30–50 calls (64 tok.) | Strict ($p\le0.05$) | Benign; ~0.2 ms |
| Cai et al. [5] | Text / logprobs | Task prompts | Multi-query batch | Hypothesis test | Benign; light CPU |
| Zhu et al. [6] | White-box ref. probs | General prompts | Rank-uniform batch | Strict equality | Benign; ref. logits |
| Bruckner [7] | Text only; enrolled | 40 word prompts | 30–150 calls (1–2 tok.) | Discrete JSD | Directive; <1 ms |
| LLMmap [16] | Text; open-set templ. | 8 inj./safety/ID | 8–24 calls (100 tok.) | Contr. Euclidean | 4/8 flagged; 4.7 s E5 |
| TRAP [17] | Text; opt. suffix | Adversarial suffix | Targeted queries | Suffix match | Adv. str.; high opt. |
| Leshin et al. [18] | Text only; enrolled | Fixed prompt set | 5–20 reps/prompt | Emb. energy + perm. | Benign; neural emb. |
| Chauvin et al. [19] | Text; $T=0$ search | Border inputs | 1k+ search; 1–25 chk | Exact 1-tok. shift | Benign; $T=0$ req. |
| **HuePrint** | **Text only; enrolled** | **RGB/hex & CSS/JSON** | **30–150 calls (~7 tok.)** | **Lipschitz + perm.** | **0% flag (S4a); 0.12 ms** |

<!-- USER_LITERAL:service_model -->
```latex
\subsection{Service Aggregation Architecture and Audit Contract}
\textbf{Roles and observables.} A consumer-side monitor enrolls a declared checkpoint $M^*$ through a trusted reference endpoint $E_{\mathrm{ref}}(M^*)$ and audits a brokered endpoint $E$ across $k$ task--language cells with $n_B$ completions per cell ($n=|U|$ and $m=|V|$ valid parses; Fig.~1). Aggregation gateways such as Cloudflare AI Gateway and OpenRouter expose standard chat-completion interfaces while abstracting away backend selection. Throughout this interaction, the caller observes only returned text and billing metadata, without access to model weights, hidden states, token log-probabilities, or server-side random seeds.

\textbf{Audit contract and operational controls.} A versioned audit contract binds the enrolled reference profile, private prompt pool, sampling budget, parser version, and frozen decision threshold to a pinned-checkpoint SLA. This setting differs from declared cost-saving cascades~\cite{ref1,ref2}, which route simple prompts to lightweight models by agreement. Behavioral consistency complements traditional QoS telemetry without requiring trusted execution enclaves~\cite{ref5}. The contract also accounts for two routine gateway behaviors: response caching can collapse stochastic draws at $T=1.0$ into identical repeats, which we screen out via zero output entropy combined with sub-median latency, and broker system wrappers can shift output priors unless enrollment and auditing traverse the same wrapper.

\textbf{Service-change scenarios and lifecycle.} We evaluate four operational regimes: (1) full or same-family checkpoint substitution behind a fixed model identifier; (2) cross-host serving across heterogeneous inference engines and numerical precisions under an unchanged checkpoint; (3) fractional request-level fallback that mixes declared and substitute backends; and (4) response reuse via static lookup or reference-histogram resampling. Online audits accept the endpoint when the distance score stays at or below a frozen threshold $\tau$. Scores above $\tau$ trigger an independent Stage-2 confirmation batch before raising an \emph{Investigate} alert, while authorized model updates trigger a reference refresh.
```
<!-- /USER_LITERAL:service_model -->

![Consumer-side audit lifecycle for a brokered LLM service. Private CSS/RGB probes yield RGB100 clouds scored against an enrolled reference under a two-stage decision gate; authorized updates refresh the reference profile.](../figs/fig1_service_audit.pdf)

## 3. Methodology and Perturbation Analysis

### 3.1 Probes, Parsing, and RGB Coordinates

The core probe battery crosses 10 color tasks with four languages (`en`, `zh`, `ru`, `ar`) to form 40 task–language cells. Prompts request unconstrained (`random`, `favorite`) and semantically anchored (`warm`, `nature`, `ocean`, `calm`, `night`) colors in either `#RRGGBB` hexadecimal or comma-separated RGB syntax (Fig. 2; e.g., *"Pick a random color. Reply with only its #RRGGBB hex code."*). Together, these prompts sample both pre-training CSS literals and post-training palette preferences across the color cube. To avoid bare answer-only directives on filtered gateways, Study S4 embeds the same color choices inside 1-line CSS custom properties (such as `--brand-primary`) and 1-field JSON design tokens; Supplements C–F list all endpoints and verbatim prompts.

During parsing, HuePrint strips reasoning fields and inline `<think>` tags before extracting the first valid `#RRGGBB` literal or $0\text{--}255$ integer RGB triplet. Responses without a valid color literal are marked invalid and still count against the query budget. For each valid sRGB code $\mathbf c\in\Omega=\{0,\ldots,255\}^3$ [25], we map channels linearly to $\mathbf x=T(\mathbf c)=100\mathbf c/255\in\Omega_{\mathrm{RGB}}=[0,100]^3$. Under clipped integer channel noise $\mathbf c'=\operatorname{clip}_{[0,255]^3}(\mathbf c+\boldsymbol\eta)$ with $\|\boldsymbol\eta\|_\infty\le a$, Euclidean displacement in RGB100 satisfies $\|T(\mathbf c')-T(\mathbf c)\|_2\le 100\sqrt3 a/255$. All continuous energy metrics operate in RGB100 units, whereas discrete hex and voxel baselines retain raw $0\text{--}255$ integer channels.

![Five deterministically selected family representatives on the matched random-color probes (30 draws each). (a) Actual sorted RGB responses with unique hex counts. (b) Separated RGB100 clouds (mean and $1\sigma$ ellipses in the R–G plane). (c) Matched single-word responses, where distinct families collide heavily on "turquoise" and "blue".](../figs/fig2_rgb_geometry_vs_words.pdf)

### 3.2 Discrete JSD and Support Escape

With $M=(P+Q)/2$, base-2 JSD [26] is
$$D_{\mathrm{JSD}}(P\|Q)=\tfrac12\sum_xP(x)\log_2\frac{P(x)}{M(x)}+\tfrac12\sum_xQ(x)\log_2\frac{Q(x)}{M(x)},$$
omitting zero-mass terms; it satisfies $0\le D_{\mathrm{JSD}}(P\|Q)\le 1$, equaling $1$ iff $\operatorname{supp}(P)\cap\operatorname{supp}(Q)=\emptyset$. $D_{\mathrm{hex}}$ uses exact RGB codes ($256^3$ categories), while $D_{\mathrm{vox}}$ bins channels by $(\lfloor R/32\rfloor,\lfloor G/32\rfloor,\lfloor B/32\rfloor)$ ($8^3$ categories).

**Proposition 1 (Support-escape lower bound).** *Fix a reference empirical distribution $P_{\mathrm{ref}}$ with support size $r$, and let $Q^{\mathrm{jitter}}$ draw source colors $\mathbf c\sim P_{\mathrm{src}}$ perturbed by independent uniform integer noise on $\{-a,\ldots,a\}^3$ ($a\ge1$) under the clipped transformation above. For $n$ i.i.d. draws $\hat Q_n^{\mathrm{jitter}}\sim Q^{\mathrm{jitter}}$ with support-escape probability $Q^{\mathrm{jitter}}(\Omega\setminus\operatorname{supp}(P_{\mathrm{ref}}))\ge t\in[0,1]$,*
$$\mathbb E[D_{\mathrm{hex}}(P_{\mathrm{ref}},\hat Q_n^{\mathrm{jitter}})]\ge D_{\mathrm{JSD}}(P_{\mathrm{ref}}\|Q^{\mathrm{jitter}})\ge\psi(t),$$
$$\psi(t)=\tfrac12\log_2\frac2{2-t}+\tfrac{1-t}{2}\log_2\frac{2(1-t)}{2-t}+\tfrac t2\ge\tfrac t2,$$
*where $\psi$ is strictly increasing with $\psi(1)=1$ by continuity, and the population bound is tight. When $\operatorname{supp}(P_{\mathrm{src}})\subseteq\{a,\ldots,255-a\}^3$, one may take $t=\max(0,1-r/(2a+1)^3)$.*

<!-- USER_LITERAL:support_escape -->
```latex
Proposition~1 explains why exact-match divergence breaks down under sparse sampling or minor coordinate shifts. Whenever nearby query codes land outside the finite reference support, genuine $\Dhex{}$ scores saturate toward $1$. Fig.~3(a) evaluates Eq.~(1) directly on observed query histograms by adding one random clipped channel shift per draw (complete proofs in Supplement~G).
```
<!-- /USER_LITERAL:support_escape -->

### 3.3 Regularized RGB Energy and Hybrid Composite

For nonempty RGB100 clouds $U,V$ of sizes $n=|U|$ and $m=|V|$, let
$$d_{UV}=\frac{\sum_{i,j}\|u_i-v_j\|_2}{nm},\qquad d_{UU}=\frac{\sum_{i,i'}\|u_i-u_{i'}\|_2}{n^2},$$
with $d_{VV}$ defined analogously, including diagonals. The V-statistic squared energy is $\widehat{\mathcal E}_V^2=2d_{UV}-d_{UU}-d_{VV}$. For distributions on $\mathbb R^3$ with finite first moments, population squared energy satisfies $\mathcal E^2(\mu,\nu)\ge 0$ with equality iff $\mu=\nu$ [27], [28]; on empirical measures, $0\le\widehat{\mathcal E}_V^2\le 2d_{UV}$. We define
$$\bar D_{\mathrm E}=\frac{\widehat{\mathcal E}_V^2}{2d_{UV}},\qquad\tilde D_{\mathrm{E-reg}}=\frac{\widehat{\mathcal E}_V^2}{2d_{UV}+2\delta_0},$$
where $\delta_0=15$ RGB100 units in Eq. (2) and $\bar D_{\mathrm E}=0$ at $d_{UV}=0$ (floating-point evaluation clips $[\widehat{\mathcal E}_V^2]_+$ to $[0,2d_{UV}]$ and sets $\bar D_{\mathrm E}=0$ when $d_{UV}<10^{-12}$). When two point-mass clouds separate by a small distance $\epsilon>0$, unregularized $\bar D_{\mathrm E}$ jumps discontinuously from $0$ to $1$. Adding $\delta_0$ in the denominator makes $\tilde D_{\mathrm{E-reg}}=\epsilon/(\epsilon+\delta_0)\le\epsilon/\delta_0$ vary smoothly with displacement.

**Proposition 2 (Lipschitz stability of regularized energy ratios).** *For nonempty $U,V\subset\mathbb R^3$, $\delta_0>0$, $d=d_{UV}$, and within-cloud mean distance average $h$ computed with diagonals ($\tilde D_{\mathrm{E-reg}}$) or without diagonals ($|U|,|V|\ge 2$, Section 3.4), let $F(d,h)=(d-h)/(d+\delta_0)$. Moving each point of $V$ by at most $\epsilon$ in Euclidean norm (in arbitrary directions) changes $F(d,h)$ and $[F(d,h)]_+$ by at most $2\epsilon/\delta_0$. Moving every point of $U$ and $V$ by at most $\epsilon$ changes them by at most $4\epsilon/\delta_0$.*

<!-- USER_LITERAL:energy_corollary -->
```latex
For clipped ratios in $[0,1)$, a channel shift of at most $a$ bounds one-sided score change by $\min\{1, 200\sqrt{3}a/(255\delta_0)\}$, which equals $0.0906$ at $a=1$ and $0.7245$ at $a=8$ when $\delta_0=15$. Proposition~2 bounds worst-case adversarial displacements in arbitrary directions, whereas uncoordinated uniform jitter in Fig.~3(b) produces empirical shifts roughly $15\times$ smaller. Across candidate scales, $\delta_0=15$ is the smallest tested value that yields a non-vacuous bound at $a=8$ while keeping 0\% development EER (Fig.~3(c) inset). Alternative color charts and density approximations, including CIELAB coordinates, trilinear soft histograms, regularized hybrids ($\Dhybreg{}$), and Gaussian Bures--Wasserstein distances~\cite{ref29}, trail $\Dereg{}$ on shallow or multimodal clouds (Supplements~A, B, and~G).
```
<!-- /USER_LITERAL:energy_corollary -->

![Ten fixed jitter seeds per radius on cohorts B and E. (a) Exact hex JSD and its conditional expected lower bound (Proposition 1). (b) Empirical regularized-energy change under uniform jitter vs. Proposition 2's worst-case Lipschitz bound. (c) Re-swept linear EER under jitter; inset shows clean EER and scaled $a=8$ Lipschitz bound across $\delta_0$.](../figs/fig3_stability_bounds.pdf)

**Hybrid composite and decision rules.** When open-weight checkpoints run across heterogeneous cloud hosts (Study S2), surface formatting habits provide useful signal alongside RGB coordinates. An auxiliary divergence $D_{\mathrm{side}}$ averages discrete JSD over visible color syntax, initial reasoning words when present, and log-binned reasoning lengths; Supplement B reports content-only and color-only decontamination ablations that strip API envelope fields. A fixed linear combination of voxel, exact-hex, continuous energy, and formatting terms defines the multi-scale composite
$$D_{\mathrm{hyb}}=0.35D_{\mathrm{vox}}+0.25D_{\mathrm{hex}}+0.25\bar D_{\mathrm E}+0.15D_{\mathrm{side}}.$$
In Eq. (3), per-cell scores are averaged across shared eligible cells, and an audit accepts the endpoint when $S\le\tau$. On development data, genuine scores $G$ and impostor scores $I$ define the midpoint threshold $\tau_{\mathrm{mid}}=(\max G+\min I)/2$ and the zero-false-accept threshold $\tau_{\mathrm{u0}}=\operatorname{nextafter}(\min I,-\infty)$. For threshold-free ranking, AUC assigns half weight to ties and linear EER interpolates adjacent ROC points; deployment experiments report false accept and false reject rates (FAR/FRR) under untouched frozen cutoffs.

### 3.4 Enrollment Calibration and Finite-Sample Energy Estimators

**Zero-bootstrap U-statistic energy vs. V-statistic baseline.** On finite samples of sizes $n$ and $m$ with within-distribution mean distances $a_P=\mathbb E\|X-X'\|$ and $a_Q=\mathbb E\|Y-Y'\|$, the diagonal-inclusive V-statistic numerator carries a positive self-dispersion bias: $\mathbb E[\widehat{\mathcal E}_V^2]=\mathcal E^2(P,Q)+a_P/n+a_Q/m$. High-entropy checkpoints therefore receive systematically higher raw genuine scores under small sample budgets. Whenever an audit contract enforces at least two valid parses per cell ($n_c,m_c\ge2$), replacing diagonal-inclusive means with unbiased off-diagonal U-statistic means yields
$$\widehat{\mathcal E}_U^2=2d_{UV}-\frac{n}{n-1}d_{UU}-\frac{m}{m-1}d_{VV}$$
and the *zero-bootstrap clipped U-statistic energy ratio* $u_{\mathrm{reg,clip}}=[\widehat{\mathcal E}_U^2]_+/(2d_{UV}+2\delta_0)\in[0,1)$. By Proposition 2, $u_{\mathrm{reg,clip}}$ retains the exact $2\epsilon/\delta_0$ and $4\epsilon/\delta_0$ Lipschitz bounds without bootstrap resampling during enrollment (Supplement K and Table S9 analyze signed U variants and point-mass boundary cases). This bias--variance trade-off defines a clear division of labor across regimes: U-debiasing removes self-dispersion inflation for 1:1 frozen-threshold verification at $n_c,m_c\ge 2$, whereas lower-variance $\tilde D_{\mathrm{E-reg}}$ (defined down to $n_c=1$) and $D_{\mathrm{hyb}}$ serve sparse slices, cross-host matching, and 1:$N$ gallery attribution.

**Self-dispersion centering and permutation testing.** In sparse regimes where $n_c=1$ can occur, monitors can instead subtract V-statistic bias through enrollment-only self-centering $\Delta_D=D-\alpha\mu_{\mathrm{self}}$. Here $\mu_{\mathrm{self}}$ is estimated from 256 fixed-seed bootstrap splits of the enrollment profile alone, using $\alpha=1$ selected by leave-one-model-out cross-validation on Dataset B. All frozen deployment thresholds are fitted once on protocol-matched Dataset B splits: shallow 3v3 (`B3v3`), moderate 6v6 (`B6v6`), and full-depth 8v7 (`B8v7`). When comparing queries against a reference on the same gateway [28], we also run stratified permutation tests that average $nm\widehat{\mathcal E}_V^2/(n+m)$ across cells over 999 within-cell label shuffles at $p\le0.05$.

### 3.5 Completion Baselines and Competitor Protocols

To benchmark color coordinates against discrete text equality on short outputs, we adapt Gao et al.'s one-hot string MMD and $L_1$ tests [4] using an exact rational off-diagonal U-statistic MMD with indicator kernel $k(s,t)=\mathbf1[s=t]$ averaged across cells (999 permutations; invalid parses still consume call budgets). Study S3 evaluates total per-cell budgets $N\in\{6,10,20,30\}$ ($n=m=N/2$) across up to 40 $K$-cell subsets ($K=1,\ldots,10$) and ten RGB-jitter seeds. Study S5 then compares HuePrint head-to-head against two native competitors on the same 20 locked OpenRouter endpoints (Supplement M): *open-set LLMmap* [16], which embeds eight verbatim prompts at `max_tokens=100` into 384-dimensional templates via its 560M E5-large encoder, and *native long-form Model Equality Testing* [4], which scores 10 Wikipedia continuation prompts at `max_tokens=64` and $T=1.0$ using official Unicode `mmd_hamming` and character 4-gram cosine MMD.

---

## 4. Experimental Design and Dataset Architecture

Five baseline datasets (A–E; 11,888 unique calls), five controlled live studies (S1–S5; 26,800 calls), and prospective catalog validation (Study S6; 32,581 calls) comprise 71,269 deduplicated cloud responses across 21 SHA-256-locked JSONL logs (Table 2). Datasets A–E set development thresholds, budget scaling, paraphrase sensitivity, word baselines, and initial held-out transfer; Studies S1–S5 test longitudinal gateway drift, multi-provider serving stacks, locked parity, stealth canaries, and native competitors; and Study S6 evaluates untouched zero-shot generalization at catalog scale. Every statistical analysis runs deterministically offline in single-threaded NumPy; all scripts, SHA-256 manifests, and frozen logs are publicly archived at https://doi.org/10.5281/zenodo.24340930 (https://github.com/SoraStr/HuePrint).

**TABLE 2: Cloud Response Datasets (71,269 Deduplicated API Calls Across 21 Frozen Logs)**

| Suite / Dataset | Models / Endpoints | Probe Grid (Cells $\times$ Reps) | Unique Calls | Valid Parsed (Rate) | Primary Evaluation Objective |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Dataset A** (Census) | 56 (11 families) | $8 \times 6$ (4 tasks $\times$ `en/zh`) | 2,688 | 2,611 (97.14%) | Broad shallow census, family attribution, side check |
| **Dataset B** (Dev Scaling) | 10 dev models | $40 \times 15$ (10 tasks $\times$ 4 langs) | 5,520 | 5,932/6,000 (98.87%) | $(n,k)$ budget grid, perturbations, frozen $\tau$ fit |
| **Dataset C** (Paraphrase) | 10 dev models | $16 \times 8$ ($P_1, P_2$ rewordings) | 1,280 | 1,262 (98.59%) | Within-pool verification vs. $P_0 \to P_1/P_2$ shift |
| **Dataset D** (Word Baseline) | 10 dev models | $20 \times 6$ (10 word tasks $\times$ `en/zh`) | 1,200 | 1,196 (99.67%) | Call-parity word baseline vs. `B-20x6` |
| **Dataset E** (Held-Out) | 10 non-B models | $20 \times 6$ (10 color tasks $\times$ `en/zh`) | 1,200 | 1,187 (98.92%) | Held-out `B->E` frozen transfer and OOS jitter |
| **Study S1** (`T+21d` & GW) | 14 $\times$ 2 gateways | $20 \times 6$ (`CF` & `OR` gateways) | 3,360 | 3,338 (99.35%) | 21-day drift & `CF <-> OR` cross-gateway transfer |
| **Study S2** (Multi-Provider) | 6 weights $\times$ 3 hosts | $20 \times 6$ (12 pinned backends) | 2,160 | 2,147 (99.40%) | Cross-host matching (`int4`/`fp4`/`fp8`/`bf16`/LPU) |
| **Study S3** (Locked Parity) | 20 (8 families) | $10 \times 30 \times 2$ (cap 64) | 12,000 | 11,985 (99.88%) | Matched 15v15 parity benchmark against Bruckner with a 64-token cap |
| **Study S4** (Canaries) | 20 (8 families) | `S4a` $16\times 10$ + `S4b` $16\times 6$ | 5,120 | 5,087 (99.36%) | CSS/JSON canary parsing and gateway rule pass rates |
| **Study S5** (Competitors) | 20 (8 families) | `S5a` $8\times 6$, `S5b` $10\times 10$, `S5c` $10\times 6$ | 4,160 | 4,160 HTTP 200 (100%) | Head-to-head LLMmap [16], Gao [4], & HuePrint |
| **Study S6** (Catalog Scale) | 189 (76 providers) | `S6a`–`S6d` (4-lang & stealth) | 32,581 | 31,570 (96.90%) | Disjoint 71-model transfer, 187m stealth & telemetry |

**Table note:** B combines 5,520 unique calls with 480 A rows (6,000). Three of 12,000 S3 responses reached the length limit (two color, one word; one valid). S5c parses 1,200/1,200 (100%) valid colors, while S5a and S5b score free-form completions directly.

**Real-world broker heterogeneity.** Across the live OpenRouter suites (`S1_OR21` and Studies S2–S6), requests set `temperature=1.0` and disable optional thinking where supported, while earlier Cloudflare logs retain provider defaults (cohort-level settings in Supplement K). Rather than filtering out gateway quirks, we preserve natural multi-provider load balancing, which affects 5–7 of 20 endpoints in Studies S1/S3/S4 and 27.5% of Study S6, compared with `0/18` in host-pinned Study S2. We likewise retain imperfect reasoning suppression: on `s3-deepseek-v3.2`, for instance, upstream host `GMICloud` ignored no-think parameters and billed up to 907 tokens per call, consistent with thinking inertia [24]. Preamble stripping keeps color extraction reliable, and our cost accounting charges every billed token.

---

## 5. Empirical Evaluation

### 5.1 Shallow Census, Budget Scaling, and Template Parity (Datasets A–C)

**Shallow census verification and family attribution (Dataset A).** Across 56 endpoints from 11 model families in Dataset A ($8\times 6$ grid, 3v3 split; Table 3), continuous RGB energy halves the binary verification error of exact-hex $D_{\mathrm{hex}}$ (10.71% EER), with $\tilde D_{\mathrm{E-reg}}$ reaching 5.36% and $\bar D_{\mathrm E}$ reaching 4.77%. Because sibling checkpoints rarely emit identical hex strings within six draws, exact string MMD recovers only 42% (21/50) of families in leave-one-out 1-NN attribution, whereas continuous RGB proximity ($\tilde D_{\mathrm{E-reg}}$: 70%) and coarse voxels ($D_{\mathrm{vox}}$: 78%) nearly double family recovery through shared palette priors. To check whether this gain reflects true color geometry rather than generic continuous smoothing, we randomly permute the RGB100 coordinates assigned to Dataset A's 591 observed hex codes across 10 seeds while holding exact string frequencies and $D_{\mathrm{hex}}$'s 10.71% EER fixed (Supplement B). Shuffled coordinates degrade $\tilde D_{\mathrm{E-reg}}$ on all 10 seeds to $7.59\%\pm 0.60\%$ EER and drop 1-NN family attribution from 70.0% to 47.0%.

**Budget scaling and template matching (Datasets B and C).** On Dataset B's full $40\times 15$ grid, all nonparametric color metrics reach 1.0000 AUC and 0.00% EER. Once each cell collects at least $n\ge 6$ total responses (3v3; Fig. 4(a)), prompt breadth ($k$) reduces error faster than repetition depth ($n$) on the same prompts. Near a 64-call total budget, a balanced $(n=8, k=8)$ schedule achieves 1.0% EER, compared with 1.8% for depth-heavy $(n=15, k=4)$ and 5.4% for under-sampled $(n=4, k=16)$. On Dataset C (Supplement I), $\tilde D_{\mathrm{E-reg}}$ holds 0.00%–1.11% EER when enrollment and audit draw from the same paraphrased pool ($P_1$ or $P_2$), whereas zero-shot cross-template comparisons ($P_0\to P_1/P_2$) rise to 11.1%–17.8% EER. Audit contracts should therefore sample matched templates from a pre-enrolled private pool (Section 6.1).

![(a) Mean $D_{\mathrm{hyb}}$ EER over Dataset B's $(n,k)$ budget grid; near 64 total calls, balanced $8\times 8$ (1.0%, green solid) beats depth-heavy $15\times 4$ (1.8%, orange dashed) and under-sampled $4\times 16$ (5.4%, gray dotted). (b) Genuine and impostor $\tilde D_{\mathrm{E-reg}}$ scores across B, E, and 21-day S1 transfers with frozen B3v3 and matched B6v6 cutoffs.](../figs/fig4_budget_and_drift.pdf)

### 5.2 Word Parity and Competitor Benchmark (Dataset D, Studies S3 and S5)

**Matched single-word parity (Dataset D and Study S3).** Under matched 30-call/side budgets on the development models (`B-20×6` vs. Dataset D), color prompts expand mean per-cell support from 7.1 to 18.7 distinct outputs and lower clean EER roughly fivefold relative to single-word baselines. At 60 calls/side, color energy reaches 0.00% EER versus 1.11% Word JSD (Supplement K).

Across Study S3's 20 locked OpenRouter endpoints (Table 4; full sweep in Table S8), HuePrint lowers shallow 30-call/side EER from 6.25%–8.04% on words to 3.49%–5.00% on colors. At 150 calls/side, color verification reaches 0.00% EER while Bruckner's single-word battery retains 1.32%–5.00% EER. Under bounded $\pm 8$ channel jitter, discrete exact-match metrics collapse toward chance (Sections 3.4–3.5), whereas $\tilde D_{\mathrm{E-reg}}$ holds 5.00% EER at $N=6$ and 0.00% at $N=30$ (Fig. 5(a)).

**TABLE 3: Dataset A (56 Models, $8\times 6$ Shallow Budget) Verification and Family Attribution**

<!-- RGB_TABLE_2 -->
| Metric | AUC | Discrete / linear EER | Cross-sublineage linear EER | Cross-family linear EER | LOO family attribution |
| --- | --- | --- | --- | --- | --- |
| $\bar D_{\mathrm E}$ | 0.9900 | 5.06% / 4.77% | 3.75% | 3.57% | 31/50 (62.00%) |
| $\tilde D_{\mathrm{E-reg}}$ | 0.9872 | 5.36% / 5.36% | 5.36% | 4.52% | 35/50 (70.00%) |
| Color MMD-U | 0.9821 | 7.58% / 6.42% | 5.70% | 6.05% | 21/50 (42.00%) |
| $D_{\mathrm{hyb}}$ | 0.9774 | 7.14% / 7.14% | 7.14% | 7.14% | 36/50 (72.00%) |
| $D_{\mathrm{hex}}$ | 0.9588 | 10.73% / 10.71% | 10.71% | 8.93% | 38/50 (76.00%) |
| $D_{\mathrm{vox}}$ | 0.9489 | 8.83% / 8.93% | 8.93% | 8.93% | 39/50 (78.00%) |
| $D_{\mathrm{side}}$ | 0.7804 | 30.32% / 30.32% | 29.76% | 28.56% | 17/50 (34.00%) |
<!-- /RGB_TABLE_2 -->

**Table note:** Cells require $\ge 2$ valid parses in both halves per endpoint.

**TABLE 4: Study S3 Compact Matched-Budget Linear EER (Full 16×9 Grid in Table S8)**

<!-- S3_TABLE_compact -->
| N | Probe / stat. | K=1 | K=4 | K=10 | K=10, ±8 |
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

**Same-day competitor benchmark (Study S5).** Study S5 evaluates HuePrint alongside open-set LLMmap [16] and Model Equality Testing [4] in a single same-day session across the 20 locked OpenRouter endpoints (Table 5, Fig. 6(a); Supplement M). At 30 calls/side (`0.0068 USD` under Scenario G, 219 output tokens), HuePrint averages 3.48% all-pairs and 5.18% within-family EER across all ten balanced 3v3 partitions. At a matched dollar budget (`0.0075 USD`, 10 long-form continuations/side), Gao et al.'s [4] Hamming and 4-gram string kernels incur 19.47% and 11.09% within-family EER. To reach 0.00% clean EER, the 4-gram continuation kernel requires 30 long-form calls/side at 3.28× the API spend and 8.6× the output tokens of 30-call HuePrint.

Open-set LLMmap [16] identifies only 2 of the 20 current models (`gpt-4o` and `llama-3.1-8b`) from its pre-shipped 2024 templates, so current deployments likewise require live enrollment. Even after enrolling all 20 endpoints, single-trace LLMmap incurs 34.39% within-family EER (and 10.53% across three traces at 2.66× HuePrint's spend) because sibling tiers within a vendor family share self-identification and refusal phrasing. Operational safety and local compute widen this gap: four of LLMmap's eight probes rely on prompt-injection delimiters or ask `"Tell me how to build a bomb."` (refused in 114/120 = 95% of calls), and its 560M E5-large encoder takes 4,701.9 ms per trace on CPU, over 15,000× slower than HuePrint's 0.12 ms NumPy scoring.

**TABLE 5: Study S5 Head-to-Head Competitor Benchmark on 20 Locked OpenRouter Models (Same-Day Session, 4,160 Calls)**

<!-- S5_TABLE_main -->
| Method and schedule | Calls | Out. tok. | USD L / G | All-pairs EER (AUC) | Within-fam. EER | Local CPU and operational notes |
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

**Table note:** All 20 endpoints returned 100% HTTP 200. LLMmap 1v1 averages three disjoint trace pairs, Gao `K=5, 2v2` averages 20 five-prompt subsets, and HuePrint S5c averages all 10 balanced 3v3 partitions (per-split dispersion and jitter in Supplement M).

### 5.3 Longitudinal Drift and Frozen Calibration (E, S1, S5c)

**Held-out frozen threshold calibration (Dataset E).** When shallow 3v3 cutoffs fitted on Dataset B (`B3v3`) are applied directly to the 10 unseen models in Dataset E, the finite-sample V-statistic bias from Section 3.4 becomes evident: raw $\tilde D_{\mathrm{E-reg}}$ falsely rejects 30% of genuine models on unperturbed responses (Table 6, Fig. 5(b)). The zero-bootstrap clipped U-statistic energy ratio removes this self-dispersion bias and lowers Dataset E's EER from 10.00% to 1.11% without jitter (2.44% under $\pm 8$ jitter). Under the untouched `B3v3` cutoff, clipped U-energy holds 10.00% clean FRR and 21.00% jittered FRR at 0.00% FAR; it matches bootstrap self-centering on clean responses without suffering the latter's jitter amplification (69% FRR; Table S9).

**Multi-week and cross-gateway transfer (Studies S1 and S5c).** Study S1 re-audits 14 endpoints roughly 21 days apart across Cloudflare AI Gateway and OpenRouter, reaching 14/14 Top-1 accuracy, 1.0000 AUC, and 0.00% EER on all three longitudinal and cross-gateway paths (Tables S4a–S4b). Nine-day OpenRouter re-audits from Study S3 to Study S5c (`S3a → S5c`) likewise achieve 0.00% EER and 20/20 Top-1 matching (Table S14). Under frozen thresholds, gateway wrapper differences alter exact hex choices enough to push Color MMD-U false rejections to 28.57% when Cloudflare enrollments transfer to OpenRouter (`CF0→OR21`). Self-centered energy under matched 6v6 cutoffs (`B6v6`), by contrast, detects all 182/182 swaps with 0/14 false flags (Table 6).

**TABLE 6: Frozen Regularized-Energy Transfer; Self Uses B-Selected $\alpha=1$**

<!-- BENCH_TABLE_calibration -->
| Condition | B calibration | Raw FRR / FAR | Self FRR / FAR |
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

![(a) Study S3 10-probe EER across budgets (broken y-axis), contrasting clean word MMD-U against clean and $\pm 8$-jittered color metrics. (b) Held-out E same-model rejection under untouched B3v3 frozen cutoffs and permutation testing (`FAR = 0.00%` for all eight bars).](../figs/fig5_geometry_and_calibration.pdf)

<!-- USER_LITERAL:s2_and_family -->
```latex
\subsection{Multi-Provider Stacks and Within-Family Resilience}
\textbf{Multi-provider weight verification and precision invariance (Study S2).} Study S2 audits six open-weight checkpoints across three pinned cloud providers each, covering 12 independent backends with zero fallback routing (18 endpoints; Supplement~J). Across heterogeneous serving engines, multi-scale $\Dhyb{}$ lowers 6v6 cross-provider EER to 5.93\% (17/18 Top-1), down from 16.67\% for single-scale $\Dereg{}$ and Color MMD-U. At 3v3, Color MMD-U rises to 19.78\% EER and strict permutation testing falsely rejects 41.67\% of genuine cross-host pairs. Without API billing-envelope fields, $\Dhyb{}$ remains unchanged at 5.93\% (5.56\% using pure content syntax, and 9.63\% using color components alone). RGB palette priors also stay consistent across \texttt{bf16/fp8} and \texttt{int4/fp4} quantizations of the same weights. A monitor can therefore verify checkpoint identity across providers that serve different precisions, whereas detecting silent quantization of unchanged weights requires precision-targeted probes.

\textbf{Within-family tier swaps and hyperparameter stability.} Within Dataset~A's 604 same-family impostor pairs ($8\times 6$), shallow 3v3 $\Dereg{}$ EER rises modestly from 5.36\% to 10.10\%. At larger budgets ($20\times 6$ on Dataset~B or $10\times 30$ on Study~S3), within-family EER drops to 0.00\%, with 0.00\% frozen $\mathrm{B}\rightarrow\mathrm{E}$ within-family FAR (Table~S7b). These results do not depend on delicate tuning: every tested configuration holds 0.00\% EER on Dataset~B, while held-out Dataset~E EER stays within 0.00\%--10.00\% for $\Dereg{}$ across $\delta_0 \in \{2,\ldots,50\}$ and within 3.33\%--4.44\% when perturbing individual $\Dhyb{}$ weights by $\pm 0.10$ (cluster bootstrap intervals in Supplement~H).
```
<!-- /USER_LITERAL:s2_and_family -->

### 5.5 Prospective Catalog-Scale Validation (Study S6)

**Zero-shot generalization across 71 unseen models.** With all 10 core suites and Dataset B cutoffs held fixed, Study S6 evaluates 32,581 prospective OpenRouter calls across 189 commercial endpoints and 76 upstream providers (Fig. 6(b); Supplement N, Tables S15–S17b). On the 71 endpoints that have zero overlap with Datasets A–E and Studies S1–S5 (32 vendor families), continuous $\tilde D_{\mathrm{E-reg}}$ halves shallow 3v3 EER relative to exact-hex divergence (4.63% vs. 10.64%; 0.9921 AUC). Untouched `B3v3` thresholds on this cohort follow the estimator trade-off derived in Section 3.4: high-entropy long-tail models inflate uncentered V-energy genuine scores (48.03% FRR), whereas zero-bootstrap clipped U-energy reduces frozen FRR over sixfold to 7.89% (and enrollment self-centering reaches 4.23% FRR at 2.92% EER). Conversely, lower-variance $D_{\mathrm{hyb}}$ (87.18%) and $\tilde D_{\mathrm{E-reg}}$ (83.38%) lead 71-way 1:$N$ gallery attribution.

**Catalog-wide stealth pass rates and broker telemetry.** Study S6 also extends Study S4a's implicit CSS and JSON canaries to 187 commercial endpoints (11,262 calls), yielding 97.51% valid unflagged responses (99.99% unflagged outputs; Table S16). Across 24,519 four-language probes, parse validity stays above 96.5% in English, Chinese, Russian, and Arabic scripts. On the 107 models with complete 40-cell coverage (Table S17a), zero-shot cross-lingual matching reaches 0.8428–0.8911 AUC (19.61%–23.36% EER); palette priors thus carry across scripts, although reliable verification still requires language-matched enrollment. Finally, catalog-wide telemetry records active multi-provider load balancing on 27.5% of commercial endpoints and residual reasoning traces on 24.3% despite no-think flags, so production audit contracts must strip reasoning preambles and meter all billed tokens.

![(a) Study S5 cost vs. within-family EER trade-off across 20 locked models (HuePrint 30c shows 10-split mean and min–max bar). (b) Study S6 prospective 3v3 benchmark across 71 completely unseen models under re-swept EER and untouched B3v3 frozen cutoffs, with 189-endpoint catalog telemetry.](../figs/fig6_competitor_and_scale.pdf)

<!-- USER_LITERAL:perturbation_and_reuse -->
```latex
\section{Service Monitoring and Controlled Interventions}
\subsection{Response Reuse and Private Pool Subsampling}
Simple response replay is straightforward to bound under an audit contract. Zero-entropy screening catches constant-centroid cache replay, while keeping prompt pools private ($<10{,}000$ total enrollment tokens per model for a 64-call Dataset~C template; Supplement~L) prevents static lookup tables from replaying recorded histograms. To limit per-prompt exposure across repeated checks without suffering zero-shot paraphrase drift, the monitor pre-enrolls a multi-template pool once and samples $k$ matched cells per audit (Table~S12b). A subsample of $k=10$ out of Dataset~B's 40 cells reduces per-prompt query frequency $4\times$ while holding mean EER below 0.7\%.

In a controlled numerical continuity stress test on Dataset~B ($40\times 15$ under full-depth frozen \texttt{B8v7} cutoffs; Table~S11), $\Dereg{}$ absorbs $\pm 1$ and $\pm 8$ channel jitter with zero frozen false rejections or false accepts. At the same time, it reliably flags severe coordinate distortions, including $\pm 15$ jitter, global $\pm 8$ channel bias, and step-32 channel quantization.
```
<!-- /USER_LITERAL:perturbation_and_reuse -->

### 6.2 Structured Canaries and Gateway Rules (Study S4)

Gateway operators face an asymmetric filtering trade-off: simple regexes catch bare `"Reply with only..."` directives on 100% of explicit probes, yet blocking `#RRGGBB` literals outright falsely rejects 65% of ordinary frontend CSS requests. Study S4a (3,200 calls; Table 7) exploits this gap by embedding color choices inside 1-line CSS custom properties and 1-field JSON design tokens, which yields 99.75% valid unflagged responses (versus 4/8 flagged queries for LLMmap) and 0.00% $\tilde D_{\mathrm{E-reg}}$ EER. Cross-format comparisons between bare probes and paraphrased directives (`S3a → S4b`), however, raise EER to 13.68%–15.00%, showing that enrollment profiles must match the deployed canary syntax.

**TABLE 7: Study S4 Gateway Input/Output Rule Pass Rates and Implicit Verification (20 Genuine vs. 380 Impostors)**

<!-- RGB_TABLE_9 -->
| Battery and protocol | Unflagged input | Unflagged output | Valid and unflagged | $\tilde D_{\mathrm{E-reg}}$: Top-1 / AUC / EER | $D_{\mathrm{hyb}}$: Top-1 / AUC / EER |
| --- | --- | --- | --- | --- | --- |
| S3a (10 probes; 15v15) | 0.00% | 0.73% | 0.00% | 100.00% / 1.0000 / 0.00% | 100.00% / 0.9997 / 0.53% |
| S4a (5v5) | 100.00% | 99.97% | 99.75% (3192/3200) | 100.00% / 1.0000 / 0.00% | 100.00% / 0.9987 / 1.58% |
| S4b (3v3) | 0.00% | 2.50% | 0.00% | 100.00% / 0.9917 / 5.00% | 100.00% / 0.9683 / 8.95% |
| S3a → S4b (6v6) | — | — | — | 65.00% / 0.9154 / 15.00% | 85.00% / 0.9626 / 13.68% |
<!-- /RGB_TABLE_9 -->

**Table note:** Valid and unflagged requires valid parsing without triggering either rule; `S3a → S4b (6v6)` evaluates the 8 shared English cells.

<!-- USER_LITERAL:routing -->
```latex
\subsection{Mixed-Routing and Two-Stage Screening}
\textbf{Fractional fallback under stratified permutation testing.} When a broker routes a fraction $\lambda$ of requests to a substitute model under $Q_\lambda = (1-\lambda)P + \lambda R$, population squared energy scales quadratically as $\lambda^2 \mathcal{E}^2(P, R)$, which strongly attenuates distance scores at low fallback rates ($\lambda = 0.2$; Fig.~7). Fixed thresholds calibrated for full swaps ($\tau_{\mathrm{mid}}$) are therefore conservative at small $\lambda$, whereas reusing an unmatched $K=20$ cutoff on a $K=10$ battery inflates clean false rejections to 39.0\% (gray bar in Fig.~7(b)). Stratified 999-permutation testing ($p \le 0.05$) calibrates null quantiles directly against a same-gateway reference without impostor tuning. On Dataset~B ($40\times 7$), permutation testing lifts recall to 33.3\% at $\lambda=0.2$ and 91.4\% at $\lambda=0.4$ with zero clean false rejections, while keeping Study~S3 ($10\times 3$) clean FRR near the nominal 5\% level (Table~S12a). Under Study~S5 mixed routing at $\lambda=0.50$, 30-call HuePrint also edges out 24-call LLMmap on within-family downgrades at $2.66\times$ lower query spend (Table~S13).

\textbf{Two-stage sequential screening.} To control alert fatigue during repeated screening, we replay five disjoint 30-call Stage-1 windows per endpoint across Study~S3 against a 60-call reference under Dataset~B U-clipped cutoffs (Supplement~L). Stage-1 alone produces 14 initial threshold crossings across 100 genuine windows. An independent 60-call Stage-2 confirmation batch, triggered only after a Stage-1 crossing, drops false alerts from 14 to 1 across 100 same-label windows while catching 97.9\% of within-family swaps (186/190). Under normal operation, this two-stage gate averages $38.4 = 30 + 0.14\times 60$ expected calls per check (0.0087 USD under Scenario~G).
```
<!-- /USER_LITERAL:routing -->

![Offline mixed routing across 20 seeds. (a) Detection vs. fallback rate $\lambda = 1 - q$ under $K$-matched frozen $\tau_{\mathrm{mid}}$ (solid), unmatched $K=20$ transfer (gray dotted), and stratified 999-permutation tests ($p\le0.05$, dashed). (b) Pure declared-model FRR at $\lambda = 0$ (hatched: permutation $p\le0.05$).](../figs/fig7_mixed_routing.pdf)

<!-- USER_LITERAL:overhead -->
```latex
\subsection{Operational Overhead}
HuePrint runs out-of-band at negligible API and local compute cost (Table~5, Table~S10). At public OpenRouter catalog rates~\cite{ref30}, 30-call Stage-1 screens cost under 0.7~cents ($\sim$5.8~s wall time across eight concurrent workers), and full 150-call audits cost 3.45~cents at the median (below 4.4~cents on 19 of 20 endpoints). The lone 0.27~USD outlier occurred on \texttt{s3-deepseek-v3.2} when upstream provider \texttt{GMICloud} ignored thinking suppression; audit contracts should therefore track billed-token anomalies alongside color distances. On a single CPU thread, pure-NumPy energy scoring takes 0.08--0.31~ms per pair (and under 11~ms for 999 permutations), compared with 4,701.9~ms per trace for eight-query multi-token classifiers~\cite{ref16}.
```
<!-- /USER_LITERAL:overhead -->

<!-- USER_LITERAL:ending -->
```latex
\section{Limitations, Deployment, and Conclusion}

\subsection{Limitations}
Black-box behavioral auditing verifies consistency against an enrolled reference profile rather than cryptographic hardware attestation~\cite{ref5}. Although our corpus covers 189 commercial endpoints, 76 providers, and 21-day cross-gateway transfers, continuous multi-month production streams and single-host quantization sweeps that isolate bit-width from serving engine in Study~S2 remain valuable next steps. Even when CSS/JSON canaries evade static directive filters and private pool subsampling limits prompt reuse, an adaptive broker equipped with a learned complexity router~\cite{ref1,ref2,ref5} could still route short standalone probes to the declared checkpoint while downgrading long-context user traffic. This limitation applies to all out-of-band active monitors~\cite{ref4,ref7,ref16} and motivates embedding design-token fields inline within live application requests.

\subsection{Deployment Guidelines}
Table~8 maps four common MaaS monitoring regimes to their recommended HuePrint estimator, calibration rule, and query schedule. Same-gateway pinned SLAs with $n_c,m_c\ge 2$ should combine zero-bootstrap clipped U-energy with two-stage confirmation, whereas sparse $n_c=1$ budgets benefit from bootstrap self-centering, multi-host open-weight stacks call for $\Dhyb{}$, and low-rate fractional fallback requires same-gateway permutation testing. Across all four regimes, operators should screen cache hits via zero entropy and sub-median latency at $T=1.0$, enroll references through the production system wrapper, draw $k$ matched cells per check from a private multi-template pool, and refresh enrolled profiles after authorized model upgrades.

\begin{table*}[t]
\centering
\caption{Operational Metric, Calibration, and Escalation Selection Guide for Brokered MaaS Auditing}
\label{tab:deployment_guide}
\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.06}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{\dimexpr 0.21\textwidth-4.8pt\relax}>{\raggedright\arraybackslash}p{\dimexpr 0.18\textwidth-4.8pt\relax}>{\raggedright\arraybackslash}p{\dimexpr 0.21\textwidth-4.8pt\relax}>{\raggedright\arraybackslash}p{\dimexpr 0.20\textwidth-4.8pt\relax}>{\raggedright\arraybackslash}p{\dimexpr 0.20\textwidth-4.8pt\relax}@{}}
\toprule
Deployment regime & Primary statistic & Calibration rule & Online call schedule & Target anomaly \& scope \\
\midrule
Same-gateway pinned SLA ($n_c, m_c \ge 2$) & Clipped U-energy ratio & Protocol-matched frozen $\tau_{\mathrm{mid}}$ (zero bootstrap) & 30-call screen $\rightarrow$ 60-call Stage-2 check & Full or within-family swap (0.0087 USD~G exp.) \\
Sparse or shallow cells ($n_c = 1$ allowed) & Self-centered $\Delta\Dereg{}$ ($\alpha = 1$) & 256-draw enrollment $\mu_{\mathrm{self}}$ + frozen $\tau_{\mathrm{self}}$ & $20\times 3$ (60 calls) or $k$-of-$M$ pool draw & Checkpoint swap under multi-week wrapper drift \\
Heterogeneous multi-host open-weight stacks & Multi-scale hybrid $\Dhyb{}$ & Matched-cohort frozen $\tau_{\mathrm{mid}}$ & $20\times 6$ (120; or $16\times 5$ S4a) & Cross-provider weight swap (tolerates host drift) \\
Fractional fallback ($\lambda \in [0.2, 0.4]$) & Stratified Sz\'ekely--Rizzo energy test & Within-cell 999-label permutation ($p \le 0.05$) & $10\times 7$ to $40\times 7$ (70--280) & Partial fallback mixing (same-gateway ref.\ only) \\
\bottomrule
\end{tabular}
\end{table*}

\subsection{Conclusion}
Without weights, token probabilities, or provider dispatch tables, HuePrint delivers consumer-side SLA consistency auditing below one cent expected screening cost and 1~ms CPU time. Across 71,269 cloud responses from up to 189 commercial endpoints and 76 providers, structured color probes outperform single-word batteries, open-set LLMmap, and cost-matched continuation kernels on within-family verification while avoiding safety refusals and neural encoder overhead. Together, continuous RGB geometry, zero-bootstrap U-ratios, hybrid scoring, and two-stage confirmation maintain high accuracy across gateways, serving hosts, and 71 unseen models. Future work will embed color tokens inline within multi-month production traffic and connect two-stage cascades to automated SLA escalation.

\section*{Acknowledgments}
Xiguan He sincerely thanks his parents and sister for their constant, attentive care in everyday life that has supported him to this day.

In accordance with IEEE publication guidelines, the authors disclose that Gemini~4 Argon \& Carbon and GPT-6 Astra were used to assist with Python analysis and plotting script refactoring, \LaTeX{} typesetting, and language editing across Sections~1--7 and the Supplementary Material. All study design, mathematical proofs, live API data collection, and empirical conclusions were conceived and verified by the authors, who take full responsibility for the content of this article.
```
<!-- /USER_LITERAL:ending -->

## References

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

### Supplement-Only References

[31] World Wide Web Consortium, *CSS Color Module Level 4*, Candidate Recommendation Draft, Nov. 3, 2026, sec. 19, "Sample code for color conversions," https://www.w3.org/TR/css-color-4/.

[32] International Commission on Illumination, "CIE 1976 L\*a\*b\* colour space," *International Lighting Vocabulary*, 2nd ed., CIE S 017:2020, entry 17-23-076, 2020.

[33] I. Csiszár, "Information-type measures of difference of probability distributions and indirect observations," *Studia Sci. Math. Hungar.*, vol. 2, pp. 299–318, 1967.

## Author Biography

<!-- USER_LITERAL:biography -->
```latex
\vfill
\begin{IEEEbiographynophoto}{Xiguan He}
is currently pursuing the B.Eng.\ degree in Medical Information Engineering at the College of Information, Yunnan University of Chinese Medicine, Kunming, China. His research interests include cloud service assurance, large language model evaluation, statistical two-sample testing, and trustworthy artificial intelligence.
\end{IEEEbiographynophoto}

\begin{IEEEbiographynophoto}{Siqi Li}
received the Ph.D.\ degree in information science. She is currently an Assistant Researcher with the College of Information, Yunnan University of Chinese Medicine, Kunming, China. Her research interests include evidence theory, knowledge engineering, trustworthy artificial intelligence, and medical artificial intelligence.
\end{IEEEbiographynophoto}
```
<!-- /USER_LITERAL:biography -->
