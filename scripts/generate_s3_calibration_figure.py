#!/usr/bin/env python3
"""Figure 5: Broken-axis S3 parity curves (with Word baseline) & Held-out E decisions (with Clipped U-ratio)."""
from pathlib import Path
import json
import statistics as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

ROOT = Path(__file__).resolve().parents[1]
baseline = json.loads((ROOT / 'results/benchmark/baseline_results.json').read_text())['results']
exact_mmd = json.loads((ROOT / 'results/diagnostics/exact_mmd_baselines.json').read_text())['results']
cal_full = json.loads((ROOT / 'results/benchmark/calibration_results.json').read_text())
calibration = cal_full['operating_points']
permutation = cal_full['energy_permutation_tests']
u_ops = json.loads((ROOT / 'results/energy_u/results.json').read_text())['operating_points']

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 8,
    'axes.titlesize': 9,
    'axes.labelsize': 8,
    'xtick.labelsize': 7.8,
    'ytick.labelsize': 7.8,
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    'svg.fonttype': 'none',
    'svg.hashsalt': 'hueprint-s3-calibration-20261201',
    'axes.spines.top': False,
    'axes.spines.right': False,
})

fig = plt.figure(figsize=(7.16, 2.75))
gs = GridSpec(2, 2, figure=fig, height_ratios=[1.0, 2.75], width_ratios=[1.04, 1.12],
              left=.075, right=.988, top=.76, bottom=.175, hspace=.13, wspace=.34)
ax_top = fig.add_subplot(gs[0, 0])
ax_bot = fig.add_subplot(gs[1, 0], sharex=ax_top)
ax_b = fig.add_subplot(gs[:, 1])

data = {'baseline': [], 'calibration': []}
ns = [6, 10, 20, 30]

# Curves for Panel (a): broken y-axis magnifying 0-9.5% while showing 50% jitter collapse on top
series_specs = [
    ('S3_color', 'string_mmd_u', 'jitter8', '-', 's', '#D55E00', '#D55E00', 'Color MMD-U ±8'),
    ('S3_word', 'string_mmd_u', 'clean', ':', '^', '#64748B', 'white', 'Word MMD-U clean'),
    ('S3_color', 'string_mmd_u', 'clean', '--', 'o', '#D55E00', 'white', 'Color MMD-U clean'),
    ('S3_color', 'energy_reg', 'clean', '--', 'o', '#0072B2', 'white', 'Color E-reg clean'),
    ('S3_color', 'energy_reg', 'jitter8', '-', 's', '#0072B2', '#0072B2', 'Color E-reg ±8'),
]

for ds, metric, cond, ls, mk, col, mfc, lbl in series_specs:
    src = exact_mmd if metric == 'string_mmd_u' else baseline
    vals = [
        100 * st.mean(
            r['eer'] for r in src
            if r['dataset'] == ds and r['K'] == 10 and r['n_total_per_cell'] == n and r['metric'] == metric and r['condition'] == cond
        )
        for n in ns
    ]
    for sub_ax in (ax_top, ax_bot):
        sub_ax.plot(ns, vals, ls, color=col, marker=mk, markersize=4.2,
                    markerfacecolor=mfc, markeredgewidth=1.0, linewidth=1.5, label=lbl)
    data['baseline'].append({'dataset': ds, 'metric': metric, 'condition': cond, 'eer_pct': vals})

ax_top.set_ylim(45.5, 53.5)
ax_top.set_yticks([50])
ax_top.spines['bottom'].set_visible(False)
ax_top.tick_params(axis='x', which='both', bottom=False, labelbottom=False)
ax_top.set_title('(a) S3 10-probe parity (broken y-axis)', pad=6)
ax_top.grid(axis='y', alpha=.18)

ax_bot.set_ylim(-0.5, 9.6)
ax_bot.set_yticks([0, 4, 8])
ax_bot.set_xticks(ns)
ax_bot.set_xlabel('Total responses per cell (N)')
ax_bot.set_ylabel('Linear EER (%)')
ax_bot.grid(axis='y', alpha=.18)

# Diagonal axis-break marks
d = .016
kwargs = dict(transform=ax_top.transAxes, color='#475569', clip_on=False, lw=.9)
ax_top.plot((-d, +d), (-d * 2.2, +d * 2.2), **kwargs)
kwargs.update(transform=ax_bot.transAxes)
ax_bot.plot((-d, +d), (1 - d * 0.8, 1 + d * 0.8), **kwargs)

h_a, l_a = ax_bot.get_legend_handles_labels()
fig.legend(h_a, l_a, loc='upper center', bbox_to_anchor=(.28, .995), ncol=3,
           fontsize=6.9, frameon=False, columnspacing=.65, handlelength=1.6, handletextpad=.3)

# --- Panel (b): Held-out E decisions including Zero-Bootstrap Clipped U-ratio ---
u_clean_frr = 100 * next(
    r['frr'] for r in u_ops
    if r['scenario'] == 'E_clean' and r['calibration'] == 'B3v3' and r['threshold_kind'] == 'tau_mid' and r['metric'] == 'u_reg_clipped'
)
u_jit_frr = 100 * st.mean(
    r['frr'] for r in u_ops
    if r['scenario'].startswith('E_jitter8_seed') and r['calibration'] == 'B3v3' and r['threshold_kind'] == 'tau_mid' and r['metric'] == 'u_reg_clipped'
)

bar_specs = [
    ('raw', 'Raw V-reg', '#64748B'),
    ('self_Bcv', 'Self-centered V', '#E69F00'),
    ('u_clipped', 'Clipped U (0-boot.)', '#0072B2'),
    ('permutation', 'Energy perm.', '#009E73'),
]

for i, (variant, lbl, col) in enumerate(bar_specs):
    if variant == 'u_clipped':
        values = [u_clean_frr, u_jit_frr]
    elif variant == 'permutation':
        values = [
            100 * st.mean(r['same_model_rejection_rate'] for r in permutation if r['scenario'] == cond or r['scenario'].startswith(cond + '_seed'))
            for cond in ['E_clean', 'E_jitter8']
        ]
    else:
        values = [
            100 * st.mean(
                r['frr'] for r in calibration
                if (r['scenario'] == cond or r['scenario'].startswith(cond + '_seed'))
                and r['calibration'] == 'B3v3' and r['metric'] == 'energy_reg' and r['variant'] == variant and r['threshold_kind'] == 'tau_mid'
            )
            for cond in ['E_clean', 'E_jitter8']
        ]
    xs = [j + (i - 1.5) * 0.19 for j in range(2)]
    ax_b.bar(xs, values, width=0.175, color=col, label=lbl)
    for x0, y in zip(xs, values):
        ax_b.text(x0, y + 1.4, f'{y:.0f}%', ha='center', va='bottom', fontsize=6.8,
                  weight='bold' if variant == 'u_clipped' else 'normal',
                  color='#004b76' if variant == 'u_clipped' else '#1e293b')
    data['calibration'].append({'variant': variant, 'frr_pct': values})

ax_b.set(
    xticks=[0, 1], xticklabels=['Clean held-out E', '±8 RGB jitter'],
    ylabel='Same-model FRR (%)', ylim=(0, 86),
    title='(b) Held-out E frozen decisions (B3v3)',
)
ax_b.grid(axis='y', alpha=.18)
ax_b.set_axisbelow(True)
ax_b.text(.03, .94, 'FAR = 0.00% across all 8 bars', transform=ax_b.transAxes,
          ha='left', va='top', fontsize=7.0, color='#334155')

h_b, l_b = ax_b.get_legend_handles_labels()
fig.legend(h_b, l_b, loc='upper center', bbox_to_anchor=(.755, .995), ncol=2,
           fontsize=7.0, frameon=False, columnspacing=.75, handlelength=1.4)

fig.canvas.draw()
renderer = fig.canvas.get_renderer()
bounds = fig.bbox
for obj in fig.findobj(match=matplotlib.text.Text):
    if not obj.get_visible() or not obj.get_text():
        continue
    bb = obj.get_window_extent(renderer)
    if bb.width == 0 or bb.height == 0:
        continue
    assert bounds.x0 - 1.0 <= bb.x0 and bb.x1 <= bounds.x1 + 1.0, ('fig5', obj.get_text(), 'x clip')
    assert bounds.y0 - 1.0 <= bb.y0 and bb.y1 <= bounds.y1 + 1.0, ('fig5', obj.get_text(), 'y clip')

out = ROOT / 'figs/fig5_geometry_and_calibration'
fig.savefig(out.with_suffix('.pdf'), metadata={'Creator': 'HuePrint offline analysis', 'CreationDate': None, 'ModDate': None})
fig.savefig(out.with_suffix('.svg'), metadata={'Date': None})
out.with_suffix('.svg').write_text('\n'.join(line.rstrip() for line in out.with_suffix('.svg').read_text().splitlines()) + '\n')
(ROOT / 'results/diagnostics/figure5_data.json').write_text(json.dumps(data, indent=2) + '\n')
print('Wrote figure 5 PDF and SVG.')
