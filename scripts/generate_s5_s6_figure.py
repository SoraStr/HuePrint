#!/usr/bin/env python3
"""Figure 6: Head-to-head Study S5 competitor trade-off and Study S6 189-endpoint scale validation."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'figs'
AUDIT = ROOT / 'results/diagnostics'
OUT.mkdir(exist_ok=True)
AUDIT.mkdir(parents=True, exist_ok=True)

s5 = json.loads((ROOT / 'extensions/competitor_benchmark_20261120/results/s5_results.json').read_text())
op = json.loads((ROOT / 'results/diagnostics/operational_diagnostics.json').read_text())
s6 = json.loads((ROOT / 'extensions/scale_validation_20261130/results/s6_results.json').read_text())
s3_ov_all = json.loads((ROOT / 'results/service_audit/overhead.json').read_text())['aggregate']
s3_ov = next(x for x in s3_ov_all if x['cohort'] == 'S3_color' and x['role'] == 'query')

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 8,
    'axes.titlesize': 9,
    'axes.labelsize': 8,
    'xtick.labelsize': 7.5,
    'ytick.labelsize': 7.8,
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    'svg.fonttype': 'none',
    'svg.hashsalt': 'hueprint-s5-s6-20261201',
    'axes.spines.top': False,
    'axes.spines.right': False,
})

fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(7.16, 2.86), gridspec_kw={'width_ratios': [1.08, 1.12]})
fig.subplots_adjust(left=.068, right=.988, bottom=.185, top=.75, wspace=.32)

# --- Panel (a): Study S5 Cost vs. Within-Family EER Pareto Frontier ---
a_llm = s5['S5a_LLMmap_OpenSet']
b_gao = s5['S5b_Gao_LongForm']
c_hp = s5['S5c_HuePrint_Anchor']
hp_10split = op['study_s5c_all_balanced_3v3_splits']['summary']

pts_llmmap = [
    (100 * a_llm['overhead']['1trace_8calls']['usd_G_median'], a_llm['verification']['1v1_8calls_mean_3disjoint']['within_family_eer_pct']),
    (100 * a_llm['overhead']['3trace_24calls']['usd_G_median'], a_llm['verification']['3v3_24calls_rep012v345']['within_family_eer_pct']),
]
pts_gao_ham = [
    (100 * b_gao['overhead']['K5_2v2_10calls']['usd_G_median'], b_gao['verification_mmd_hamming']['K5_2v2_10calls_mean20']['within_family_eer_pct']),
    (100 * b_gao['overhead']['K10_3v3_30calls']['usd_G_median'], b_gao['verification_mmd_hamming']['K10_3v3_30calls']['within_family_eer_pct']),
    (100 * b_gao['overhead']['K10_5v5_50calls']['usd_G_median'], b_gao['verification_mmd_hamming']['K10_5v5_50calls']['within_family_eer_pct']),
]
pts_gao_4g = [
    (100 * b_gao['overhead']['K5_2v2_10calls']['usd_G_median'], b_gao['verification_mmd_4gram']['K5_2v2_10calls_mean20']['within_family_eer_pct']),
    (100 * b_gao['overhead']['K10_3v3_30calls']['usd_G_median'], b_gao['verification_mmd_4gram']['K10_3v3_30calls']['within_family_eer_pct']),
]
hp_30_x = 100 * c_hp['overhead']['3v3_30calls']['usd_G_median']
hp_30_y = hp_10split['energy_reg_within_fam_eer_pct']['mean']
hp_30_ymin = hp_10split['energy_reg_within_fam_eer_pct']['min']
hp_30_ymax = hp_10split['energy_reg_within_fam_eer_pct']['max']
hp_150_x = 100 * s3_ov['catalog_scenario_gpt4o_usd_median']
hp_150_y = 0.0

ax_a.axhspan(-5.8, 6.2, xmin=0, xmax=0.33, color='#e6f4ea', alpha=0.60, zorder=0)

ax_a.plot([p[0] for p in pts_llmmap], [p[1] for p in pts_llmmap], '--^', color='#C0392B', lw=1.35, ms=5.5,
          label='LLMmap [16] (4/8 flagged)')
ax_a.plot([p[0] for p in pts_gao_ham], [p[1] for p in pts_gao_ham], ':s', color='#D97706', lw=1.35, ms=4.8,
          label='Gao [4] Hamming MMD')
ax_a.plot([p[0] for p in pts_gao_4g], [p[1] for p in pts_gao_4g], '-.D', color='#7C3AED', lw=1.3, ms=4.6,
          markerfacecolor='white', mew=1.1, label='Gao [4] char 4-gram')

ax_a.errorbar([hp_30_x], [hp_30_y], yerr=[[hp_30_y - hp_30_ymin], [hp_30_ymax - hp_30_y]],
              fmt='none', ecolor='#0072B2', elinewidth=1.3, capsize=3, zorder=4)
ax_a.plot([hp_30_x, hp_150_x], [hp_30_y, hp_150_y], '-o', color='#0072B2', lw=2.0, ms=5.8,
          zorder=5, label='HuePrint E-reg (0% flag)')

# Spacious non-overlapping annotations
ax_a.annotate('1v1 (8c, 4.7s CPU,\n95% q1 refused)', xy=pts_llmmap[0],
              xytext=(1.05, 31.2), fontsize=6.9, color='#991b1b',
              arrowprops=dict(arrowstyle='->', color='#C0392B', lw=.7, shrinkA=0, shrinkB=3))
ax_a.annotate('3v3 (24c, 14.1s)', xy=pts_llmmap[1],
              xytext=(1.82, 22.2), fontsize=6.9, color='#991b1b',
              arrowprops=dict(arrowstyle='->', color='#C0392B', lw=.65, shrinkA=0, shrinkB=3))
ax_a.text(pts_gao_ham[0][0] + 0.12, pts_gao_ham[0][1] + 0.9, 'Ham. 10c', fontsize=6.9, color='#92400e')
ax_a.text(pts_gao_4g[0][0] + 0.14, pts_gao_4g[0][1] + 0.8, '4-gram 10c', fontsize=6.9, color='#5b21b6')
ax_a.annotate('4-gram 30c\n(3.28× cost)', xy=pts_gao_4g[1],
              xytext=(3.05, 12.8), fontsize=6.8, ha='center', color='#5b21b6',
              bbox=dict(boxstyle='round,pad=0.12', facecolor='white', edgecolor='none', alpha=0.85),
              arrowprops=dict(arrowstyle='->', color='#7C3AED', lw=.65, shrinkA=0, shrinkB=3,
                              connectionstyle='arc3,rad=-0.12'))
ax_a.text(pts_gao_ham[2][0], pts_gao_ham[2][1] + 2.1, 'Ham. 50c', fontsize=6.9, ha='center', color='#92400e')
ax_a.text(0.18, -4.4, 'HuePrint 30c: 5.18% (0.12 ms)', fontsize=6.8, weight='bold', ha='left', color='#004b76')
ax_a.annotate('HP 150c: 0.00%', xy=(hp_150_x, hp_150_y),
              xytext=(3.35, -4.4), fontsize=6.8, weight='bold', ha='center', color='#004b76',
              arrowprops=dict(arrowstyle='->', color='#0072B2', lw=.7, shrinkA=0, shrinkB=3))

ax_a.set(
    xlim=(0.10, 4.08), ylim=(-6.2, 37.8),
    xticks=[0.5, 1.0, 2.0, 3.0, 4.0],
    yticks=[0, 10, 20, 30],
    xlabel='Query spend per side, Scenario G (US cents)',
    ylabel='Within-family EER (%)',
    title='(a) Study S5 competitor frontier (20 models)',
)
ax_a.grid(alpha=.18)
h_a, l_a = ax_a.get_legend_handles_labels()
fig.legend(h_a, l_a, loc='upper center', bbox_to_anchor=(.265, .995), ncol=2,
           fontsize=6.9, frameon=False, columnspacing=.65, handlelength=1.6, handletextpad=.3)

# --- Panel (b): Study S6 71-Unseen-Model Disjoint Scale-Up & Frozen Transfer ---
ts = s6['S6a_71model_disjoint_3v3']['ten_split_summary']
oe_self = s6['S6a_71model_disjoint_3v3']['canonical_odd_vs_even']['energy_reg_self_alpha1']

methods = [
    'Exact hex\n(D_hex)',
    'Hybrid\n(D_hyb)',
    'Raw V-reg\n(E-reg)',
    'Clipped U\n(0-boot.)',
    'Centered\n(ΔE-reg*)',
]
eer_vals = [
    ts['hex_jsd']['eer_pct_mean'],
    ts['hybrid']['eer_pct_mean'],
    ts['energy_reg']['eer_pct_mean'],
    ts['u_reg_clipped']['eer_pct_mean'],
    oe_self['eer_pct'],
]
frr_vals = [
    np.nan,
    ts['hybrid']['frozen_B3v3_tau_mid']['frr_pct_mean'],
    ts['energy_reg']['frozen_B3v3_tau_mid']['frr_pct_mean'],
    ts['u_reg_clipped']['frozen_B3v3_tau_mid']['frr_pct_mean'],
    oe_self['frozen_B3v3_tau_mid']['frr_pct'],
]

x = np.arange(len(methods))
w = 0.36
ax_b.bar(x - w / 2, eer_vals, width=w, color='#0072B2', label='All-pairs EER (re-swept)')
frr_plot = [0.0 if np.isnan(v) else v for v in frr_vals]
ax_b.bar(x[1:] + w / 2, frr_plot[1:], width=w, color=['#E69F00', '#D55E00', '#009E73', '#009E73'],
         alpha=0.92, label='Untouched B3v3 frozen FRR')

for xi, ev in zip(x, eer_vals):
    ax_b.text(xi - w / 2, ev + 1.1, f'{ev:.1f}%', ha='center', va='bottom', fontsize=6.8, color='#004b76', weight='bold')
for xi, fv in zip(x[1:], frr_vals[1:]):
    co = '#9a3412' if fv > 20 else '#065f46'
    ax_b.text(xi + w / 2, fv + 1.1, f'{fv:.1f}%', ha='center', va='bottom', fontsize=6.8, color=co, weight='bold')
ax_b.text(x[0] + w / 2, 1.5, 'n/a', ha='center', va='bottom', fontsize=6.7, color='#64748b')

ax_b.add_patch(FancyBboxPatch(
    (0.025, 0.78), 0.95, 0.19, transform=ax_b.transAxes,
    boxstyle='round,pad=0.010,rounding_size=0.02',
    facecolor='#f1f5f9', edgecolor='#cbd5e1', linewidth=.75,
))
ax_b.text(0.50, 0.875,
          '189-endpoint catalog (76 providers, 32,581 calls):\n97.5% stealth pass (187m) · 96.5–97.5% 4-lang · 27.5% LB',
          transform=ax_b.transAxes, ha='center', va='center', fontsize=6.6, color='#1e293b')

ax_b.set(
    xticks=x, xticklabels=methods,
    ylim=(0, 72), yticks=[0, 20, 40, 60],
    ylabel='Error / rejection rate (%)',
    title='(b) Study S6 unseen 71-model scale-up (3v3)',
)
ax_b.tick_params(axis='x', labelsize=6.8)
ax_b.grid(axis='y', alpha=.18)
ax_b.set_axisbelow(True)

h_b, l_b = ax_b.get_legend_handles_labels()
fig.legend(h_b, l_b, loc='upper center', bbox_to_anchor=(.755, .995), ncol=1,
           fontsize=7.0, frameon=False, handlelength=1.5)

fig.canvas.draw()
renderer = fig.canvas.get_renderer()
bounds = fig.bbox
for obj in fig.findobj(match=matplotlib.text.Text):
    if not obj.get_visible() or not obj.get_text():
        continue
    bb = obj.get_window_extent(renderer)
    if bb.width == 0 or bb.height == 0:
        continue
    assert bounds.x0 - 1.0 <= bb.x0 and bb.x1 <= bounds.x1 + 1.0, ('fig6', obj.get_text(), 'x clip')
    assert bounds.y0 - 1.0 <= bb.y0 and bb.y1 <= bounds.y1 + 1.0, ('fig6', obj.get_text(), 'y clip')

out = OUT / 'fig6_competitor_and_scale'
fig.savefig(out.with_suffix('.pdf'), metadata={'Creator': 'HuePrint offline S5/S6 benchmark', 'CreationDate': None, 'ModDate': None})
fig.savefig(out.with_suffix('.svg'), metadata={'Date': None})
out.with_suffix('.svg').write_text('\n'.join(line.rstrip() for line in out.with_suffix('.svg').read_text().splitlines()) + '\n')
(AUDIT / 'figure6_s5_s6_data.json').write_text(json.dumps({
    's5_hueprint_30c_within_family_mean_pct': hp_30_y,
    's6_71m_eer_pct': eer_vals,
    's6_71m_frozen_b3v3_frr_pct': [None if np.isnan(v) else v for v in frr_vals],
}, indent=2) + '\n')
print('Wrote fig6_competitor_and_scale PDF and SVG.')
