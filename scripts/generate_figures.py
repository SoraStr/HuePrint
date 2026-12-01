#!/usr/bin/env python3
"""Generate vector PDF/SVG Figures 2, 3, and 4 with embedded TrueType fonts."""
from pathlib import Path
import colorsys
import hashlib
import json
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from reproduce_all import load_jsonl_clean

R = json.load(open(ROOT / 'results/corpus_stats/analysis.json'))
M = json.load(open(ROOT / 'data/reproduce_all_rgb_summary.json'))
OUT = ROOT / 'figs'
OUT.mkdir(exist_ok=True)
AUDIT = ROOT / 'results/diagnostics'
AUDIT.mkdir(parents=True, exist_ok=True)
SELECTED = {2, 3, 4} if '--fig3-only' not in sys.argv else {3}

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
    'svg.hashsalt': 'hueprint-figures-20261201',
    'axes.spines.top': False,
    'axes.spines.right': False,
})

colors = ['#6A3D9A', '#0072B2', '#D55E00', '#009E73', '#0096C7']
data = {}
validation = {}


def save(fig, name):
    if int(name[3]) not in SELECTED:
        plt.close(fig)
        return
    fig.savefig(OUT / (name + '.pdf'), metadata={'Creator': 'HuePrint offline figures', 'CreationDate': None, 'ModDate': None})
    fig.savefig(OUT / (name + '.svg'), metadata={'Date': None})
    svg = OUT / (name + '.svg')
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    plt.close(fig)


# ==============================================================================
# FIGURE 2: True RGB Output Strips + RGB100 Cloud Separation + Colliding Words
# ==============================================================================
h = load_jsonl_clean('extensions/live_validation_20261111/data/s3a_hueprint_locked64_n30.jsonl')[0]
b = load_jsonl_clean('extensions/live_validation_20261111/data/s3b_bruckner_locked64_n30.jsonl')[0]
ids = sorted(set(x['target_id'] for x in h))
selected = [next(t for t in ids if sub in t) for sub in ['claude', 'gpt', 'gemini', 'llama', 'qwen']]
families = ['Anthropic', 'OpenAI', 'Google', 'Meta', 'Qwen']

fig, (ax_strip, ax_cloud, ax_word) = plt.subplots(
    1, 3, figsize=(7.16, 2.58),
    gridspec_kw={'width_ratios': [1.08, 1.02, 1.18]},
)
fig.subplots_adjust(left=.085, right=.988, bottom=.20, top=.81, wspace=.38)

worddata = {}
rgbdata = {}

for row_idx, (tid, marker, co, family) in enumerate(zip(selected, ['o', 's', '^', 'D', 'v'], colors, families)):
    rgb = np.array([
        r['parsed']['rgb'] for r in h
        if r['target_id'] == tid and r['task_id'] == 'hex_random' and r['parsed']['status'] == 'valid'
    ])
    u, counts = np.unique(rgb, axis=0, return_counts=True)
    rgbdata[tid] = {'rgb': u.tolist(), 'count': counts.tolist(), 'n_unique': int(len(u))}

    # Sort the 30 individual draws by HSV hue then value for a clean palette barcode
    hsv_keys = [colorsys.rgb_to_hsv(*(c / 255.0)) for c in rgb]
    order = sorted(range(len(rgb)), key=lambda k: (round(hsv_keys[k][0], 2), round(hsv_keys[k][2], 2)))
    rgb_sorted = rgb[order]
    n_draws = len(rgb_sorted)
    for j, c_val in enumerate(rgb_sorted):
        ax_strip.add_patch(Rectangle(
            (j / n_draws, row_idx - 0.34), 1.0 / n_draws + 0.002, 0.68,
            facecolor=c_val / 255.0, edgecolor='none',
        ))
    ax_strip.add_patch(Rectangle((0, row_idx - 0.34), 1.0, 0.68, facecolor='none', edgecolor='#475569', linewidth=.55))
    ax_strip.text(1.03, row_idx, f'{len(u)}u', ha='left', va='center', fontsize=7.0, color='#334155')

    # Panel (b): RGB100 R vs. G cloud + 1-sigma covariance ellipse + centroid (all 5 centroids distinct)
    pts_rg = rgb[:, [0, 1]] * 100.0 / 255.0
    u_rg = u[:, [0, 1]] * 100.0 / 255.0
    ax_cloud.scatter(u_rg[:, 0], u_rg[:, 1], s=10 + counts * 5, color=co, marker=marker,
                     alpha=0.45, edgecolors='none', zorder=2)
    mu = pts_rg.mean(axis=0)
    if len(pts_rg) >= 3:
        cov = np.cov(pts_rg.T) + np.eye(2) * 1.5
        vals_e, vecs_e = np.linalg.eigh(cov)
        angle = np.degrees(np.arctan2(vecs_e[1, 1], vecs_e[0, 1]))
        w_e, h_e = 2.0 * np.sqrt(np.maximum(vals_e, 0.5))
        ax_cloud.add_patch(Ellipse(
            xy=mu, width=h_e, height=w_e, angle=angle,
            facecolor=co, alpha=0.11, edgecolor=co, linewidth=1.1, zorder=3,
        ))
    ax_cloud.scatter([mu[0]], [mu[1]], s=38, color=co, marker=marker,
                     edgecolors='white', linewidth=0.9, zorder=5, label=family)

    words = [
        r['parsed']['canonical_hex'] for r in b
        if r['target_id'] == tid and r['task_id'] == 'brk_rand_color' and r['parsed']['status'] == 'valid'
    ]
    worddata[tid] = {w: words.count(w) / len(words) for w in sorted(set(words))}

ax_strip.set(
    xlim=(0, 1.18), ylim=(len(families) - 0.55, -0.55),
    xticks=[0, 0.5, 1.0], xticklabels=['1', '15', '30'],
    yticks=range(len(families)), yticklabels=families,
    xlabel='30 sorted draws (#RRGGBB)',
    title='(a) Actual RGB responses',
)
ax_strip.spines['bottom'].set_visible(True)

ax_cloud.set(
    xlim=(-5, 105), ylim=(-5, 105),
    xticks=[0, 50, 100], yticks=[0, 50, 100],
    xlabel='R channel (RGB100)', ylabel='G channel (RGB100)',
    title='(b) RGB100 clouds (mean ± 1σ)',
)
ax_cloud.grid(alpha=.16)

# Panel (c): Stacked horizontal probability bars for top colliding words
top_words = [
    ('turquoise', '#14B8A6', 'turquoise'),
    ('blue', '#2563EB', 'blue'),
    ('cerulean', '#0284C7', 'cerulean'),
    ('purple', '#7C3AED', 'purple'),
    ('red', '#DC2626', 'red / green / teal'),
]
other_color = '#CBD5E1'

for row_idx, tid in enumerate(selected):
    wd = worddata[tid]
    p_turq = 100 * wd.get('turquoise', 0.0)
    p_blue = 100 * wd.get('blue', 0.0)
    p_cer = 100 * wd.get('cerulean', 0.0)
    p_purp = 100 * wd.get('purple', 0.0)
    p_rg = 100 * (wd.get('red', 0.0) + wd.get('green', 0.0) + wd.get('teal', 0.0))
    p_oth = max(0.0, 100.0 - (p_turq + p_blue + p_cer + p_purp + p_rg))
    segs = [
        (p_turq, '#14B8A6', 'white'),
        (p_blue, '#2563EB', 'white'),
        (p_cer, '#38BDF8', '#0f172a'),
        (p_purp, '#8B5CF6', 'white'),
        (p_rg, '#F59E0B', '#0f172a'),
        (p_oth, '#CBD5E1', '#334155'),
    ]
    left_x = 0.0
    for val_w, seg_c, txt_c in segs:
        if val_w > 0:
            ax_word.barh(row_idx, val_w, left=left_x, height=0.62, color=seg_c, edgecolor='white', linewidth=.5)
            if val_w >= 22:
                ax_word.text(left_x + val_w / 2, row_idx, f'{val_w:.0f}%', ha='center', va='center',
                             fontsize=7.0, weight='bold', color=txt_c)
            left_x += val_w

ax_word.set(
    xlim=(0, 102), ylim=(len(families) - 0.55, -0.55),
    xticks=[0, 50, 100], yticks=range(len(families)), yticklabels=[],
    xlabel='Word probability (%)',
    title='(c) Matched word probe',
)
from matplotlib.patches import Patch
word_handles = [
    Patch(facecolor='#14B8A6', label='turquoise'),
    Patch(facecolor='#2563EB', label='blue'),
    Patch(facecolor='#38BDF8', label='cerulean'),
    Patch(facecolor='#8B5CF6', label='purple'),
    Patch(facecolor='#F59E0B', label='red/grn/teal'),
    Patch(facecolor='#CBD5E1', label='other'),
]
h_cloud, l_cloud = ax_cloud.get_legend_handles_labels()
fig.legend(
    h_cloud + word_handles[:4], l_cloud + ['"turquoise"', '"blue"', '"cerulean"', '"purple"'],
    ncol=9, loc='upper center', bbox_to_anchor=(.51, .995),
    fontsize=7.0, frameon=False, handletextpad=.28, columnspacing=.68, handlelength=1.1,
)

data['fig2'] = {
    'selected': selected,
    'rgb_probe': 'hex_random',
    'word_probe': 'brk_rand_color',
    'rgb': rgbdata,
    'word_probability': worddata,
}
save(fig, 'fig2_rgb_geometry_vs_words')


# ==============================================================================
# FIGURE 3: Stability Bounds & Regularization Trade-off (Compact 3.55 in height)
# ==============================================================================
c_b, c_e = '#0072B2', '#D55E00'
fig = plt.figure(figsize=(7.16, 3.55), layout='constrained')
gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.12])
axs = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])]
x = [v['a'] for v in R['jitter']['B']]

for cohort, style, co in [('B', '-', c_b), ('E', '--', c_e)]:
    j = R['jitter'][cohort]
    axs[0].plot(x, [v['mean']['hex_genuine_mean'] for v in j], style + 'o', color=co, ms=2.5, label=cohort + ' empirical')
    axs[0].plot(x, [v['expected_hex_lower'] for v in j], style, color=co, alpha=.48, label=cohort + ' Prop. 1 bound')

j = R['jitter']['B']
empirical = []
for cohort, style, marker, co, label in [
    ('B', '-', 'o', c_b, 'Uniform jitter (B)'),
    ('E', '--', 's', c_e, 'Uniform jitter (E)'),
]:
    jc = R['jitter'][cohort]
    values = np.asarray([v['mean']['energy_score_change'] for v in jc])
    line, = axs[1].plot(x, values, style + marker, lw=1.6, ms=3.4, mfc='white', mew=.8,
                        zorder=5, color=co, label=label)
    empirical.append({'cohort': cohort, 'x': line.get_xdata().tolist(), 'y': line.get_ydata().tolist()})

axs[1].plot(x, [v['energy_bound'] for v in j], ':', lw=1.6, color='#333333', label='Prop. 2 worst-case bound')
axs[1].annotate('Worst-case adversarial shift', xy=(8, j[4]['energy_bound']), xytext=(8.8, 0.52),
                fontsize=6.9, color='#333333',
                arrowprops=dict(arrowstyle='->', color='#555555', lw=.7))
axs[1].text(6.6, 0.13, 'Uncoordinated jitter (~15× lower)', fontsize=6.9, color='#004b76')

curve_styles = []
for m, co, label in [('hex_jsd', c_e, 'Exact hex'), ('energy_reg', c_b, 'Regularized energy')]:
    for cohort in ['B', 'E']:
        style = dict(
            lw=1.7 if m == 'hex_jsd' else 2.0,
            ls='-' if cohort == 'B' else '--',
            marker=('^' if cohort == 'B' else 'v') if m == 'hex_jsd' else ('o' if cohort == 'B' else 's'),
            ms=3.6, markevery=[0, 2, 4, 6], mfc='white', mew=.8,
        )
        axs[2].plot(x, [100 * v['metrics'][m]['eer'] for v in R['jitter'][cohort]],
                    color=co, label=label + ' (' + cohort + ')', **style)
        curve_styles.append({'metric': m, 'cohort': cohort, 'style': style})

for ax, title, ylabel in zip(
    axs,
    ['(a) Support escape (Prop. 1)', '(b) Lipschitz score bound (Prop. 2)', '(c) Linear EER under RGB jitter'],
    ['Mean exact JSD', 'Score change / bound', 'EER (%)'],
):
    ax.set(xlabel='Channel jitter radius a', ylabel=ylabel, title=title, xticks=[0, 4, 8, 12, 15])
    ax.grid(alpha=.15)

axs[0].legend(fontsize=7.2, frameon=False, loc='lower right')
axs[1].legend(fontsize=7.1, frameon=False, loc='upper left', labelspacing=.22, handlelength=1.7)
axs[1].set_xlim(-.5, 15.5)
axs[1].set_ylim(-.03, 1.06)
axs[2].set_ylim(-3, 58)
axs[2].legend(fontsize=7.4, frameon=False, loc='upper center', ncol=4, columnspacing=1.0, handlelength=1.8)

# Upgraded delta_0 inset showing clean EER AND scaled a=8 Lipschitz bound on one clean axis
ins = axs[2].inset_axes([.69, .42, .28, .30])
deltas = [v['delta'] for v in R['sensitivity']['B']['energy']]
bound_a8_scaled = [10.0 * min(1.0, 200 * np.sqrt(3) * 8 / (255.0 * d)) for d in deltas]
ins.plot(deltas, bound_a8_scaled, ':', color='#475569', lw=1.2, label='bound×10')
for cohort, co, marker in [('B', c_b, 'o'), ('E', c_e, 's')]:
    ins.plot(deltas, [100 * v['eer'] for v in R['sensitivity'][cohort]['energy']],
             color=co, lw=1.25, marker=marker, ms=2.6, label=cohort)
ins.axvline(15, color='#009E73', linestyle='--', linewidth=1.0, alpha=0.85)
ins.text(17.0, 1.2, 'δ₀=15', fontsize=6.5, color='#065f46', weight='bold')
ins.set(xlabel=r'$\delta_0$', ylabel='EER (%)', xticks=[2, 15, 50], yticks=[0, 10], ylim=(-1.5, 13.5))
ins.xaxis.label.set_size(6.7)
ins.yaxis.label.set_size(6.7)
ins.xaxis.labelpad = 0
ins.tick_params(labelsize=6.5, pad=1)
ins.legend(fontsize=5.9, loc='center right', bbox_to_anchor=(1.01, 0.50), frameon=False, ncol=1, handlelength=1.0, labelspacing=.12, borderaxespad=.1)

validation['fig3b'] = {
    'empirical_curves': empirical,
    'data_source': 'results/corpus_stats/analysis.json:jitter.{B,E}',
}
save(fig, 'fig3_stability_bounds')


# ==============================================================================
# FIGURE 4: Sampling Budget Grid (Perceptual Light=Good) & Cross-Gateway Drift
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.56), layout='constrained')
grid = M['dataset_B_40u15r']['grid_2d_n_by_k']['grid_hybrid']
ns = list(grid)
ks = list(grid[ns[0]])
vals = np.array([[grid[n][k]['tie_stable_12dp_linear_eer_pct'] for k in ks] for n in ns])

im = axes[0].pcolormesh(
    np.arange(vals.shape[1] + 1) - .5,
    np.arange(vals.shape[0] + 1) - .5,
    vals, cmap='YlGnBu', vmin=0, vmax=28, rasterized=False,
)
axes[0].set_ylim(vals.shape[0] - .5, -.5)
axes[0].set(
    xticks=range(len(ks)), xticklabels=ks,
    yticks=range(len(ns)), yticklabels=ns,
    xlabel='Probe cells k (breadth)', ylabel='Repeats n (depth)',
    title=r'(a) $D_{\mathrm{hyb}}$ EER (%): ~64c $8{\times}8$ beats $15{\times}4$ & $4{\times}16$',
)
axes[0].title.set_size(8.3)
cb = fig.colorbar(im, ax=axes[0], shrink=.82)
cb.solids.set_rasterized(False)
for i in range(len(ns)):
    for j in range(len(ks)):
        axes[0].text(j, i, f'{vals[i, j]:.1f}', ha='center', va='center', fontsize=7.6,
                     color='white' if vals[i, j] > 13 else '#0f172a')
# Highlight matched ~60-64 call budgets: depth-heavy 15x4 (60c, 1.8%), balanced 8x8 (64c, 1.0%), too-shallow 4x16 (64c, 5.4%)
axes[0].add_patch(Rectangle((2 - .48, 5 - .48), .96, .96, fill=False, edgecolor='#D55E00', lw=1.5, ls='--'))
axes[0].add_patch(Rectangle((3 - .48, 2 - .48), .96, .96, fill=False, edgecolor='#009E73', lw=1.7))
axes[0].add_patch(Rectangle((4 - .48, 0 - .48), .96, .96, fill=False, edgecolor='#64748B', lw=1.3, ls=':'))

C_COMP = json.load(open(ROOT / 'results/benchmark/comparisons.json'))
C_CAL = json.load(open(ROOT / 'results/benchmark/calibration_results.json'))['operating_points']
rng = np.random.default_rng(20261111)
labels = ['B (Dev)\n3v3', 'E (Held-out)\n3v3', 'CF 21d\n6v6', 'CF→OR 21d\n6v6']
sets = ['B20x6', 'E', 'S1_CF0_CF21_6v6', 'S1_CF0_OR21_6v6']
scoredata = {}
all_pts = []

for k, name in enumerate(sets):
    mat = np.array(C_COMP[name]['matrices']['energy_reg'])
    g = mat.diagonal()
    imp = mat[~np.eye(len(mat), dtype=bool)]
    scoredata[name] = {'genuine': g.tolist(), 'impostor': imp.tolist()}
    for shift, v, co in [(-.15, g, '#0072B2'), (.15, imp, '#D55E00')]:
        axes[1].boxplot(v, positions=[k + shift], widths=.23, showfliers=False, patch_artist=True,
                        boxprops={'facecolor': co, 'alpha': .45}, medianprops={'color': 'black'})
        xs_jit = k + shift + rng.uniform(-.06, .06, len(v))
        axes[1].scatter(xs_jit, v, s=2.2, color=co, alpha=.42)
        all_pts.extend(zip(xs_jit.tolist(), v.tolist()))

tau_b3 = next(r['threshold'] for r in C_CAL if r['scenario'] == 'B3v3_development' and r['metric'] == 'energy_reg' and r['variant'] == 'raw' and r['threshold_kind'] == 'tau_mid')
tau_b6 = next(r['threshold'] for r in C_CAL if r['scenario'] == 'B6v6_development' and r['metric'] == 'energy_reg' and r['variant'] == 'raw' and r['threshold_kind'] == 'tau_mid')
axes[1].axhline(tau_b3, color='black', ls='--', lw=1.0, label=r'B3v3 frozen $\tau$ (0.148)')
axes[1].plot([1.58, 3.42], [tau_b6, tau_b6], color='#334155', ls=':', lw=1.35, label=r'B6v6 matched $\tau$ (0.113)')
ymax = max(y for _, y in all_pts)
axes[1].set_ylim(-.02, max(.68, ymax * 1.26))
axes[1].set(xticks=range(4), xticklabels=labels, ylabel='Regularized energy', title='(b) Genuine (blue) vs. impostor (orange)')
axes[1].tick_params(axis='x', labelsize=7.4)
axes[1].legend(fontsize=7.0, loc='upper left', ncol=2, frameon=False, columnspacing=.55, handlelength=1.4)

data['fig4'] = {'grid': vals.tolist(), 'scores': scoredata, 'threshold_b3v3': tau_b3, 'threshold_b6v6': tau_b6}
data['fig3'] = {'curve_styles': curve_styles, 'jitter': R['jitter']}
save(fig, 'fig4_budget_and_drift')

(AUDIT / 'figures_2_4_data.json').write_text(json.dumps(data, indent=2) + '\n')
for n in sorted(SELECTED & {3}):
    name = {3: 'fig3_stability_bounds'}[n]
    validation['fig' + str(n) + '_files'] = {
        suffix: hashlib.sha256((OUT / (name + suffix)).read_bytes()).hexdigest()
        for suffix in ('.pdf', '.svg')
    }
(AUDIT / 'figure_validation.json').write_text(json.dumps(validation, indent=2) + '\n')
print('Selected vector figures generated:', sorted(SELECTED))
