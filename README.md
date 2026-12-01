# Talk Is Cheap, Show Me Your Colors: Low-Budget Consistency Auditing for Aggregated LLM Services

**English** | [简体中文](README-ZH.md)

Official implementation, empirical corpus (**71,269 deduplicated cloud calls** across **21 frozen JSONL logs**: **38,688** calls across **15** primary logs plus **32,581** prospective Study S6 calls across **6** large-catalog logs), and offline replication package for **HuePrint** (中文名：**影色舞**), a black-box behavioral consistency auditing framework for aggregated large language model (MaaS / multi-provider gateway) services.

HuePrint elicits compact multilingual color coordinates (`#RRGGBB` and `R,G,B`) and compares empirical distributions in a continuous RGB geometric space (`RGB100`) without requiring model weights, hidden states, or honest server-reported token log-probabilities.

---

## Manuscript & Documentation

- **Zenodo Preprint & Replication Archive (Concept DOI)**: [10.5281/zenodo.24340930](https://doi.org/10.5281/zenodo.24340930)
- **Main Manuscript (12 pages, IEEE Computer Society format)**: [paper/MANUSCRIPT_EN.md](paper/MANUSCRIPT_EN.md) | [paper/ieee/main.pdf](paper/ieee/main.pdf) | Chinese sync: [paper/MANUSCRIPT_ZH.md](paper/MANUSCRIPT_ZH.md)
- **Supplementary Material (20 pages, Sections A–N, Proofs, Inventories & Extended Tables)**: [paper/SUPPLEMENT_EN.md](paper/SUPPLEMENT_EN.md) | [paper/supplement/main.pdf](paper/supplement/main.pdf) | Chinese sync: [paper/SUPPLEMENT_ZH.md](paper/SUPPLEMENT_ZH.md)
- **LaTeX Build & Packaging Guide**: [paper/LATEX_README.md](paper/LATEX_README.md) | **33-Reference Audit**: [REFERENCE_AUDIT.md](REFERENCE_AUDIT.md)

---

## Key Empirical Results (71,269 Cloud Calls: 38,688 Primary + 32,581 Study S6)

- **Low-budget separation & head-to-head parity**: At 30 calls per side ($K=10$), HuePrint lowers clean equal error rates (EERs) over a single-word battery from `4.52%–5.23%` to `0.94%–1.00%` on the development cohort (`B-20x6` vs. `D`). Across 20 locked endpoints (Study S3, 12,000 calls), 30-call EER drops from `6.25%–8.04%` to `3.49%–5.00%`, reaching `0.00%` at 150 calls/side (`60 calls/side` on the development cohort). In a same-day 20-model parity benchmark (Study S5, 4,160 calls), HuePrint averages `3.48%` all-pairs (range `1.32%–5.00%`) and `5.18%` within-family EER (range `0.00%–7.89%`; contiguous `0..2` vs. `3..5` split: `1.32%` / `0.00%`) across all ten balanced `3v3` partitions at `$0.0068` query cost. That accuracy surpasses open-set LLMmap (`10.53%–34.39%` within-family EER across `1–3` traces, `95%` safety refusal on `q1`, `4,701.9 ms` CPU latency) and equal-cost long-form continuation MMD (`11.09%–19.47%` within-family EER).
- **Continuous & multi-scale RGB gains**: Regularized energy $\tilde D_{\mathrm{E\text{-}reg}}$ halves shallow 56-endpoint census EER relative to exact-hex JSD (`5.36%` vs. `10.71%` on Dataset A). Multi-scale $D_{\mathrm{hyb}}$ cuts cross-provider open-weight EER across 12 pinned backends from `16.67%` to `5.93%` (`5.56%` after envelope/syntax decontamination, Study S2). Across 21-day cross-gateway transfers (`Cloudflare` to `OpenRouter`, Study S1), same- and different-label pairs remain fully separated by score (`0.00%` EER), and every rule catches `182/182` swaps: budget-matched `B6v6` frozen thresholds flag `1/14` same-label pairs raw (`0/14` self-centered), while stratified energy permutation testing rejects distribution equality for `6/14` of the same pairs ($\alpha = 0.05$).
- **Theoretical bounds & zero-bootstrap U-ratios**: Unified Lipschitz bounds ($2\epsilon/\delta_0$ one-sided, $4\epsilon/\delta_0$ two-sided) cover both V-statistic and U-statistic regularized energy ratios. Enrollment self-centering cuts clean held-out Dataset E FRR from `30.00%` to `10.00%` (at `0.00%` FAR), and U-statistic energy ratios eliminate the 256-draw enrollment bootstrap.
- **Operational deployment & structured canaries**: Median estimated query cost stays below `$0.04` per audit (`$0.0077–$0.0345` across 150-call S3 catalog scenarios), with warm single-pair CPU medians of `0.08–0.31 ms` (`2.39–10.15 ms` for 999 permutations). CSS/JSON schema-constrained canaries (Study S4a) reach `99.75%` (`3,192/3,200`) valid unflagged pass rate with `0.00%` energy EER. Random cell subsampling from a pre-enrolled private pool (`10` of `40` cells) achieves `0.65%` / `0.03%` mean EER at `3` / `7` query repetitions while cutting per-cell prompt reuse `4.0x`. In offline replay across `100` same-label S3 windows, a two-stage screen (`30 -> 60` calls) reduces false alerts from `14` to `1` (`1.00%`) and flags `186/190` (`97.89%`) within-family substitution windows (`38.40` expected calls, `$0.0087` G).
- **Prospective large-catalog scale validation (Study S6, 32,581 calls, 189 endpoints, 76 providers)**: Across 71 endpoints completely disjoint (`0/71` overlap) from all primary suites (32 families, 4,970 impostors, ten balanced `3v3` splits), $\tilde D_{\mathrm{E\text{-}reg}}$ halves EER versus discrete hex (`4.63%` vs. `10.64%`; `0.9921` AUC). Under untouched frozen `B3v3` cutoffs, zero-bootstrap clipped U-energy cuts FRR from `48.03%` (uncentered V) to `7.89%` (`3.20%` FAR; odd/even self-centered `4.23%` FRR, `2.92%` EER), while lower-variance $D_{\mathrm{hyb}}$ (`87.18%`) and $\tilde D_{\mathrm{E\text{-}reg}}$ (`83.38%`) lead 71-way `1:N` attribution over U-clipped (`77.89%`). Scaling S4a canaries to 187 endpoints (`11,262` calls) preserves `100.00%` unflagged input, `99.99%` unflagged output, and `97.51%` valid unflagged parses; four-language validity stays within `96.52%–97.45%` across `24,519` calls.

---

## Repository Structure

```text
HuePrint/
├── collect.py                         # Async probe collector (OpenAI CC / Anthropic Messages)
├── analyze.py                         # Core RGB100 analyzer (protocol rgb100_v1_20261111, parser 3.0)
├── reproduce_all.py                   # Offline baseline benchmark suite (Datasets A–E)
├── config/                            # Probe batteries (prompts*.json), family map, target templates
├── data/                              # 5 frozen baseline JSONL corpora (11,888 unique calls)
├── extensions/
│   ├── live_validation_20261111/      # 7 frozen live-study JSONL corpora (S1–S4, 22,640 calls) & lv_analyze.py
│   ├── competitor_benchmark_20261120/ # 3 frozen Study S5 JSONL corpora (4,160 calls), s5_analyze.py & 10 locks
│   └── scale_validation_20261130/     # 6 frozen Study S6 JSONL corpora (32,581 calls), s6_analyze.py & 8 locks
├── scripts/                           # Offline statistical audits, figure generators, verification, Zenodo packager
├── results/                           # Archived CSV/JSON outputs & integrity_manifest.json (58 SHA-256 locks)
├── paper/                             # Authoritative Markdown manuscripts, sync scripts, and compiled PDFs
├── figs/                              # Vector PDF/SVG figures (Figs. 1–7)
└── tests/                             # Unit & manuscript-integrity test suite
```

---

## Quick Start: Auditing Custom Endpoints

The active coordinate protocol is **`rgb100_v1_20261111`** (`parser_version = "3.0"`), which extracts `#RRGGBB` or `R,G,B` triplets and linearly scales `0..255` integer channels to `100 × RGB / 255` (`RGB100`) for continuous energy statistics while keeping discrete exact-hex and hard/soft voxel grids in native `0..255` units.

1. Install Python dependencies (Python >= 3.11; `collect.py` uses only the standard library, while `analyze.py` and offline scripts require `numpy` and figure generators require `matplotlib`):
   ```bash
   pip install -r requirements.txt
   ```
2. Configure your targets in a JSON file following [config/targets.example.json](config/targets.example.json) (using environment variables such as `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` for credentials), preview the probe schedule with `--dry-run`, then run collection and analysis:
   ```bash
   python3 collect.py --targets-config config/targets.example.json --prompts config/prompts.json --reps-t1 6 --reps-t0 0 --output /tmp/hueprint_audit.jsonl --dry-run
   python3 collect.py --targets-config config/targets.example.json --prompts config/prompts.json --reps-t1 6 --reps-t0 0 --output /tmp/hueprint_audit.jsonl
   python3 analyze.py --input /tmp/hueprint_audit.jsonl --output-json /tmp/hueprint_report.json
   ```

---

## Offline Reproduction & Verification

All **21 frozen JSONL response logs** (`12` baseline + `3` Study S5 primary logs, plus `6` Study S6 prospective large-catalog logs), prompt/target configurations, and archived benchmark outputs are SHA-256 locked. Digests are recorded in [results/integrity_manifest.json](results/integrity_manifest.json) (**58 baseline files**), [extensions/live_validation_20261111/lv_rgb_integrity_manifest.json](extensions/live_validation_20261111/lv_rgb_integrity_manifest.json), [extensions/competitor_benchmark_20261120/s5_integrity_manifest.json](extensions/competitor_benchmark_20261120/s5_integrity_manifest.json) (**10 Study S5 files**), and [extensions/scale_validation_20261130/s6_integrity_manifest.json](extensions/scale_validation_20261130/s6_integrity_manifest.json) (**8 Study S6 files**). Offline analysis scripts under `scripts/` install `sys.addaudithook` guards blocking network and subprocess calls, verify protected SHA-256 digests before and after execution, and write to `--output` without overwriting archived results.

Run the entire offline reproduction pipeline, manuscript integrity verification, and unit test suite into a fresh temporary directory:

```bash
OUT_DIR="$(mktemp -d "${TMPDIR:-/tmp}/hueprint-repro.XXXXXX")"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B reproduce_all.py --output "$OUT_DIR/reproduce_all_rgb_summary.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B extensions/live_validation_20261111/lv_analyze.py --dev-summary "$OUT_DIR/reproduce_all_rgb_summary.json" --output "$OUT_DIR/lv_rgb_results.json" --manifest "$OUT_DIR/lv_rgb_manifest.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B extensions/competitor_benchmark_20261120/s5_analyze.py --output "$OUT_DIR/s5_results.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B extensions/scale_validation_20261130/s6_analyze.py --output "$OUT_DIR/s6_results.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/service_audit_analysis.py --output "$OUT_DIR/service_audit"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/energy_u_analysis.py --output "$OUT_DIR/energy_u"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/protocol_routing_analysis.py --output "$OUT_DIR/protocol_audit"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/perturbation_calibration_analysis.py --output "$OUT_DIR/perturbation_diagnostics.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/mmd_truncation_analysis.py --output "$OUT_DIR/subset_mmd_diagnostics.json" --exact-mmd-output "$OUT_DIR/exact_mmd_baselines.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/sensitivity_checks.py --output "$OUT_DIR/sensitivity_checks.json"
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B scripts/operational_diagnostics.py --output "$OUT_DIR/operational_diagnostics.json"
python3 -B scripts/verify_manuscript.py
UV_OFFLINE=1 OPENBLAS_NUM_THREADS=1 uv run --offline --no-project --with numpy python -B -m unittest discover -s tests -p 'test_*.py'
```

To check table synchronization and LaTeX source parity (see [paper/LATEX_README.md](paper/LATEX_README.md)):

```bash
python3 -B paper/sync_supplement_inventory.py --check
python3 -B paper/sync_benchmark_tables.py --check
python3 -B paper/sync_service_tables.py --check
python3 -B paper/sync_s5_tables.py --check
python3 -B paper/sync_s6_tables.py --check
python3 -B paper/build_latex.py --check
```

---

## Citation & License

- **Code & analysis scripts**: [MIT License](LICENSE)
- **Manuscript, figures, documentation & empirical JSONL datasets**: [CC BY 4.0](LICENSE)

Machine-readable citation metadata is provided in [CITATION.cff](CITATION.cff) and [.zenodo.json](.zenodo.json):

```bibtex
@misc{he2026hueprint,
  author       = {He, Xiguan and Li, Siqi},
  title        = {Talk Is Cheap, Show Me Your Colors: Low-Budget Consistency Auditing for Aggregated LLM Services},
  year         = {2026},
  howpublished = {Zenodo preprint and replication package},
  doi          = {10.5281/zenodo.24340930},
  url          = {https://doi.org/10.5281/zenodo.24340930},
  note         = {Source code: https://github.com/SoraStr/HuePrint}
}
```
