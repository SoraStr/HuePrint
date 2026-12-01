#!/usr/bin/env python3
"""Vector service architecture (Fig. 1) and offline mixed-routing (Fig. 7) figures from frozen evidence."""
from pathlib import Path
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'figs'
AUDIT = ROOT / 'results/diagnostics'
SOURCE = ROOT / 'results/service_audit/routing.json'
PERM_SOURCE = ROOT / 'results/protocol_audit/routing_permutation.json'
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 8,
    'axes.titlesize': 9,
    'axes.labelsize': 8,
    'xtick.labelsize': 8,
    'ytick.labelsize': 8,
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    'svg.fonttype': 'none',
    'svg.hashsalt': 'hueprint-service-20261201',
    'axes.spines.top': False,
    'axes.spines.right': False,
})
OUT.mkdir(exist_ok=True)
AUDIT.mkdir(parents=True, exist_ok=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_figure(fig, name, min_pt=7.0):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bounds = fig.bbox
    texts = []
    for obj in fig.findobj(match=matplotlib.text.Text):
        if not obj.get_visible() or not obj.get_text():
            continue
        bbox = obj.get_window_extent(renderer)
        if bbox.width == 0 or bbox.height == 0:
            continue
        assert obj.get_fontsize() >= min_pt, (name, obj.get_text(), obj.get_fontsize())
        assert bounds.x0 - 1.0 <= bbox.x0 and bbox.x1 <= bounds.x1 + 1.0, (name, obj.get_text(), 'horizontal clipping')
        assert bounds.y0 - 1.0 <= bbox.y0 and bbox.y1 <= bounds.y1 + 1.0, (name, obj.get_text(), 'vertical clipping')
        texts.append({
            'text': obj.get_text(),
            'font_size': float(obj.get_fontsize()),
            'pixel_bounds': [float(v) for v in bbox.extents],
        })
    pdf = OUT / (name + '.pdf')
    svg = OUT / (name + '.svg')
    fig.savefig(pdf, metadata={'Creator': 'HuePrint offline service audit', 'CreationDate': None, 'ModDate': None})
    fig.savefig(svg, metadata={'Date': None})
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    info = {
        'size_inches': list(map(float, fig.get_size_inches())),
        'minimum_font_pt': min(t['font_size'] for t in texts),
        'all_text_inside_canvas': True,
        'texts': texts,
        'outputs': {str(p.relative_to(ROOT)): sha(p) for p in (pdf, svg)},
    }
    plt.close(fig)
    return info


def service_figure():
    fig = plt.figure(figsize=(7.16, 2.52))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis('off')
    boxes = {}

    # Top container: Online low-budget canary audit
    ax.add_patch(FancyBboxPatch(
        (.008, .520), .984, .455,
        boxstyle='round,pad=0.004,rounding_size=0.015',
        facecolor='#f9fbfd', edgecolor='#c9d8e4', linewidth=.85, linestyle='--',
    ))
    ax.text(.020, .942, 'Online canary audit (black-box chat API only; <1 cent expected Stage-1+2 cost)',
            ha='left', va='center', fontsize=8, weight='bold', color='#1b4965')

    # Bottom-left container: Offline enrollment & audit contract
    ax.add_patch(FancyBboxPatch(
        (.008, .140), .522, .335,
        boxstyle='round,pad=0.004,rounding_size=0.015',
        facecolor='#f4f8fb', edgecolor='#b7d0e2', linewidth=.85, linestyle='--',
    ))
    ax.text(.020, .442, 'Offline enrollment & pinned-SLA audit contract',
            ha='left', va='center', fontsize=8, weight='bold', color='#005a8d')

    def box(key, x, y, w, h, facecolor='#edf4f8', edge='#0072B2', lw=1.0):
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle='round,pad=0.006,rounding_size=0.012',
            facecolor=facecolor, edgecolor=edge, linewidth=lw,
        )
        ax.add_patch(patch)
        boxes[key] = (x, y, w, h)
        return patch

    def arrow(start, end, color='#4C5966', lw=1.0, **kw):
        ax.add_patch(FancyArrowPatch(
            start, end, arrowstyle='-|>', mutation_scale=9,
            color=color, linewidth=lw, **kw,
        ))

    # 1. Caller monitor (concrete probe example)
    box('monitor', .018, .570, .178, .320, '#f4f6f8', '#5c6b77')
    ax.text(.107, .835, '1. Caller monitor', ha='center', va='center', fontsize=8, weight='bold', color='#222')
    ax.text(.107, .735, 'Draw k private cells\nCSS / #RRGGBB probes', ha='center', va='center', fontsize=7.4, color='#333')
    ax.add_patch(FancyBboxPatch((.028, .590), .158, .072, boxstyle='round,pad=0.002,rounding_size=0.006',
                                facecolor='#ffffff', edgecolor='#cbd5e1', linewidth=.6))
    ax.text(.107, .626, '--brand-primary: #...;', ha='center', va='center', fontsize=7.1, color='#0f172a')

    # 2. Brokered service
    box('broker', .220, .570, .152, .320, '#f4f6f8', '#5c6b77')
    ax.text(.296, .835, '2. LLM broker', ha='center', va='center', fontsize=8, weight='bold', color='#222')
    ax.text(.296, .705, 'Declared ID M*\nHidden backend /\nrouting / cache', ha='center', va='center', fontsize=7.4, color='#333')

    # 3. Parse & RGB100 swatches
    box('parser', .396, .570, .174, .320, '#eef8f5', '#009E73')
    ax.text(.483, .838, '3. Parse & RGB100', ha='center', va='center', fontsize=8, weight='bold', color='#0b5345')
    ax.text(.483, .765, 'Strip reasoning → [0,100]³', ha='center', va='center', fontsize=7.1, color='#222')
    swatches = [('#7B3FF2', .413), ('#1E90FF', .451), ('#2A9D8F', .489), ('#E76F51', .527)]
    for hex_c, sx in swatches:
        ax.add_patch(Rectangle((sx, .645), .028, .078, facecolor=hex_c, edgecolor='#333333', linewidth=.5))
    ax.text(.483, .592, 'nearby codes → close vectors', ha='center', va='center', fontsize=6.8, style='italic', color='#334155')

    # 4. Geometric distance (with mini cloud icon)
    box('score', .594, .570, .184, .320, '#e8f2fa', '#0072B2', lw=1.25)
    ax.text(.686, .838, '4. Geometric score', ha='center', va='center', fontsize=8, weight='bold', color='#004b76')
    ax.text(.686, .762, 'Clipped U / E-reg / Hyb', ha='center', va='center', fontsize=7.2, color='#1e293b')
    # Mini cloud comparison inset inside box 4
    for cx, cy in [(.632, .655), (.646, .680), (.652, .642), (.638, .665)]:
        ax.add_patch(Circle((cx, cy), .0072, facecolor='#0072B2', edgecolor='white', linewidth=.4, alpha=.9))
    for cx, cy in [(.720, .675), (.735, .652), (.728, .685), (.742, .668)]:
        ax.add_patch(Circle((cx, cy), .0072, facecolor='#D55E00', edgecolor='white', linewidth=.4, alpha=.9))
    ax.plot([.654, .716], [.660, .668], color='#334155', linestyle=':', linewidth=.9)
    ax.text(.686, .596, 'score S vs. frozen τ', ha='center', va='center', fontsize=7.1, color='#0f172a')

    # 5. Two-stage sequential decision
    box('decision', .802, .570, .180, .320, '#eef6ee', '#2e7d32')
    ax.text(.892, .838, '5. Two-stage gate', ha='center', va='center', fontsize=8, weight='bold', color='#1b5e20')
    ax.text(.892, .702, 'S ≤ τ: Accept (30c)\nS > τ: Stage-2 (60c)\nConfirm → Investigate', ha='center', va='center', fontsize=7.2, color='#1e293b')

    for s, e in [((.202, .730), (.214, .730)), ((.378, .730), (.390, .730)),
                 ((.576, .730), (.588, .730)), ((.784, .730), (.796, .730))]:
        arrow(s, e)

    # Offline enrollment boxes
    box('reference', .018, .180, .212, .215, '#edf4f8', '#0072B2')
    ax.text(.124, .288, 'Trusted reference E_ref(M*)\nSame wrapper & private pool', ha='center', va='center', fontsize=7.4, color='#0f172a')

    box('profile', .274, .180, .242, .215, '#edf4f8', '#0072B2')
    ax.text(.395, .288, 'Enrolled RGB100 clouds\n& protocol-matched frozen τ', ha='center', va='center', fontsize=7.4, color='#0f172a')
    arrow((.236, .288), (.268, .288))

    # Connect enrolled profile up to Geometric score
    ax.plot([.522, .686], [.288, .288], color='#0072B2', linewidth=1.05)
    arrow((.686, .288), (.686, .562), color='#0072B2', lw=1.05)
    ax.text(.596, .330, 'enrolled ref. + τ', fontsize=7.3, ha='center', va='center', color='#005a8d')

    # Authorized refresh box & loop
    box('refresh', .792, .180, .190, .215, '#fff8e8', '#A97B27')
    ax.text(.887, .288, 'Authorized SLA update?\nRe-enroll reference', ha='center', va='center', fontsize=7.5, color='#5c4008')
    arrow((.892, .562), (.892, .403), color='#A97B27', lw=1.0, linestyle='--')
    ax.text(.938, .480, 'alert', fontsize=7.5, ha='center', va='center', color='#8a641c')

    ax.plot([.887, .887, .124], [.172, .058, .058], color='#A97B27', linewidth=.95, linestyle='--')
    arrow((.124, .058), (.124, .172), color='#A97B27', lw=.95, linestyle='--')
    ax.text(.505, .090, 'Closed-loop refresh: verify authorized upgrade  →  refresh enrolled clouds  →  resume monitoring',
            ha='center', va='center', fontsize=7.5, color='#8a641c')

    result = write_figure(fig, 'fig1_service_audit', min_pt=6.8)
    result.update({
        'architecture_boxes': boxes,
        'dual_branch_convergence': True,
        'closed_refresh_loop': True,
    })
    return result


def routing_figure():
    source = json.loads(SOURCE.read_text())
    rows = source['results']
    perm_rows = json.loads(PERM_SOURCE.read_text())['results']

    perm_map = {}
    for r in perm_rows:
        if r['subgroup'] == 'all_distinct_labels':
            perm_map[(r['protocol'], round(1.0 - r['p_honest'], 4))] = (
                100.0 * (r['perm_rejection_mean'] if r['p_honest'] < 1.0 else r['perm_genuine_frr_mean'])
            )

    fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.92), gridspec_kw={'width_ratios': [3.15, 1.80]})
    fig.subplots_adjust(left=.080, right=.985, top=.68, bottom=.165, wspace=.42)
    left, right = axes
    saved = {'curves': [], 'clean_frr': []}

    # Plot matched/calibrated frozen curves first; render unmatched S3 10x3 in muted gray dotted so its 39% FPR isn't misread as superior recall
    curve_specs = [
        ('B20_q3', '#0072B2', 'o', '-', 1.4, 'B: 20×3 (60c, frozen τ)', 'B 20×3'),
        ('B40_q7', '#D55E00', 's', '-', 1.4, 'B: 40×7 (280c, frozen τ)', 'B 40×7'),
        ('S3_10_q7', '#CC79A7', 'D', '-', 1.4, 'S3: 10×7 (70c, frozen τ)', 'S3 10×7'),
        ('S3_10_q3', '#7F8C8D', '^', ':', 1.2, 'S3: 10×3 (unmatched K=20 τ*)', 'S3 10×3*'),
    ]

    for index, (protocol, color, marker, ls, lw, legend, short) in enumerate(curve_specs):
        subset = sorted(
            [r for r in rows if r['protocol'] == protocol and r['subgroup'] == 'all_distinct_labels'],
            key=lambda r: r['p_honest'],
        )
        mixed = sorted(subset[:-1], key=lambda r: round(1.0 - r['p_honest'], 6))
        xs = np.array([round(1.0 - r['p_honest'], 6) for r in mixed])
        ys = 100 * np.array([r['rejection_mean'] for r in mixed])
        lower = 100 * np.array([r['rejection_seed_p05'] for r in mixed])
        upper = 100 * np.array([r['rejection_seed_p95'] for r in mixed])
        left.plot(xs, ys, color=color, linestyle=ls, marker=marker, markersize=3.8, linewidth=lw, label=legend)
        if ls == '-':
            left.fill_between(xs, lower, upper, color=color, alpha=.11, linewidth=0)
        saved['curves'].append({
            'protocol': protocol,
            'fallback_lambda': xs.tolist(),
            'detection_pct': ys.tolist(),
            'seed_p05_pct': lower.tolist(),
            'seed_p95_pct': upper.tolist(),
        })

        clean = subset[-1]
        value = 100 * clean['genuine_frr_mean']
        p_val = perm_map[(protocol, 0.0)]
        right.barh(index - .18, value, height=.32, color=color, alpha=0.55 if protocol == 'S3_10_q3' else 0.92, edgecolor='none')
        right.barh(index + .18, p_val, height=.32, facecolor='white', edgecolor='#009E73' if protocol == 'S3_10_q3' else color, hatch='///', linewidth=.95)
        lbl_txt = f'{value:.1f}% (K≠10)' if protocol == 'S3_10_q3' else f'{value:.1f}%'
        right.text(value + 0.9, index - .18, lbl_txt, ha='left', va='center', fontsize=7.3, color='#444444' if protocol == 'S3_10_q3' else '#111111')
        right.text(p_val + 0.9, index + .18, f'{p_val:.2f}%', ha='left', va='center', fontsize=7.3, color='#1b4332' if protocol == 'S3_10_q3' else '#333333')
        saved['clean_frr'].append({'protocol': protocol, 'frr_pct': value, 'perm_frr_pct': p_val})

    # Overlay stratified 999-permutation curves (p <= 0.05) for B 40x7 and S3 10x7
    for proto, col, mk, lbl in [
        ('B40_q7', '#D55E00', 's', 'B: 40×7 (perm. p ≤ 0.05)'),
        ('S3_10_q7', '#009E73', 'P', 'S3: 10×7 (perm. p ≤ 0.05)'),
    ]:
        p_sub = sorted(
            [r for r in perm_rows if r['protocol'] == proto and r['subgroup'] == 'all_distinct_labels' and r['p_honest'] < 1.0],
            key=lambda r: round(1.0 - r['p_honest'], 6),
        )
        px = np.array([round(1.0 - r['p_honest'], 6) for r in p_sub])
        py = 100 * np.array([r['perm_rejection_mean'] for r in p_sub])
        left.plot(px, py, color=col, linestyle='--', marker=mk, markerfacecolor='white',
                  markersize=4.0, linewidth=1.4, label=lbl)
        saved['curves'].append({'protocol': proto + '_perm005', 'fallback_lambda': px.tolist(), 'detection_pct': py.tolist()})

    left.set(
        xlim=(.175, 1.025), ylim=(-3, 105),
        xticks=[.2, .4, .6, .8, 1.0], yticks=[0, 25, 50, 75, 100],
        xlabel='Fallback mixture rate, λ = 1 − q',
        ylabel='Mixture detection (%)',
        title='(a) Fractional fallback detection vs. λ',
    )
    left.grid(alpha=.20)

    right.set(
        yticks=range(4), yticklabels=[s[6] for s in curve_specs],
        xlim=(0, 66), xticks=[0, 20, 40],
        xlabel='Clean FRR (%) at λ = 0',
        title='(b) Pure declared-model FRR',
    )
    right.invert_yaxis()
    right.grid(axis='x', alpha=.20)
    right.set_axisbelow(True)

    handles, labels = left.get_legend_handles_labels()
    handles.append(Patch(facecolor='white', edgecolor='#334155', hatch='///', linewidth=.9))
    labels.append('Hatched (b): stratified perm. (p ≤ 0.05)')
    legend = fig.legend(handles, labels, ncol=3, frameon=False, loc='upper center',
                        bbox_to_anchor=(.50, 1.00), fontsize=7.3, columnspacing=0.9, handlelength=1.8)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    lb = legend.get_window_extent(renderer)
    for ax in axes:
        assert not lb.overlaps(ax.title.get_window_extent(renderer)), 'legend overlaps title'
        assert not lb.overlaps(ax.get_window_extent(renderer)), 'legend overlaps data'

    info = write_figure(fig, 'fig7_mixed_routing', min_pt=7.0)
    info.update({
        'source': str(SOURCE.relative_to(ROOT)),
        'source_sha256': sha(SOURCE),
        'perm_source': str(PERM_SOURCE.relative_to(ROOT)),
        'perm_source_sha256': sha(PERM_SOURCE),
        'data': saved,
    })
    return info


def main():
    # Clean up legacy fig6_mixed_routing if present so figs/ has sequential fig1..fig7
    for old_ext in ('.pdf', '.svg'):
        old_p = OUT / ('fig6_mixed_routing' + old_ext)
        if old_p.exists():
            old_p.unlink()
    results = {
        'source_sha256': {
            str(Path(__file__).relative_to(ROOT)): sha(__file__),
            str(SOURCE.relative_to(ROOT)): sha(SOURCE),
        },
        'fig1': service_figure(),
        'fig7': routing_figure(),
    }
    path = AUDIT / 'service_figures_manifest.json'
    path.write_text(json.dumps(results, ensure_ascii=False, sort_keys=True, indent=2) + '\n')
    print(json.dumps({
        'manifest': str(path.relative_to(ROOT)),
        'figures': ['fig1_service_audit', 'fig7_mixed_routing'],
        'bounds_checked': True,
    }))


if __name__ == '__main__':
    main()
