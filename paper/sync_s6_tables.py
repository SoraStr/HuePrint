"""Synchronize Study S6 prospective large-catalog scale validation tables from immutable JSON."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S6_JSON = ROOT / "extensions" / "scale_validation_20261130" / "results" / "s6_results.json"


def _table(headers: list[str], rows: list[list[object]]) -> str:
    return "\n".join(
        ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    )


def render_tables(zh: bool = False) -> dict[str, str]:
    s6 = json.loads(S6_JSON.read_text(encoding="utf-8"))
    s6a = s6["S6a_71model_disjoint_3v3"]
    s6b = s6["S6b_stealth_gateway_187m"]
    s6c = s6["S6c_cross_lingual_107m"]
    s6d = s6["S6d_ecosystem_telemetry"]

    ts = s6a["ten_split_summary"]
    oe_self = s6a["canonical_odd_vs_even"]["energy_reg_self_alpha1"]

    def frozen_pair(d: dict) -> str:
        if "frozen_B3v3_tau_mid" not in d:
            return "—"
        f = d["frozen_B3v3_tau_mid"]
        if "frr_pct_mean" in f:
            return f"{f['frr_pct_mean']:.2f}% / {f['far_pct_mean']:.2f}%"
        return f"{f['frr_pct']:.2f}% / {f['far_pct']:.2f}%"

    # TABLE S15: 71-Model Disjoint Prospective 3v3 Verification & 1:N Attribution
    s15_specs = [
        ("Discrete hex ($D_{\\mathrm{hex}}$)" if not zh else "精确色号 ($D_{\\mathrm{hex}}$)", "hex_jsd"),
        ("Coarse voxel ($D_{\\mathrm{vox}}$)" if not zh else "粗体素 ($D_{\\mathrm{vox}}$)", "voxel_jsd"),
        ("Multi-scale hybrid ($D_{\\mathrm{hyb}}$)" if not zh else "多尺度混合 ($D_{\\mathrm{hyb}}$)", "hybrid"),
        ("Regularized V-energy ($\\tilde D_{\\mathrm{E-reg}}$)" if not zh else "正则化 V 能量 ($\\tilde D_{\\mathrm{E-reg}}$)", "energy_reg"),
        ("Clipped U-energy ($u_{\\mathrm{reg,clip}}$)" if not zh else "截断 U 能量 ($u_{\\mathrm{reg,clip}}$)", "u_reg_clipped"),
        ("Signed U-energy ($u_{\\mathrm{reg,sign}}$)" if not zh else "有符号 U 能量 ($u_{\\mathrm{reg,sign}}$)", "u_reg_signed"),
    ]
    s15_rows = []
    for label, key in s15_specs:
        v = ts[key]
        s15_rows.append(
            [
                label,
                f"{v['auc_mean']:.4f}",
                f"{v['eer_pct_mean']:.2f}% ± {v['eer_pct_std']:.2f}%",
                f"{v['within_family_eer_pct_mean']:.2f}%",
                f"{v['top1_pct_mean']:.2f}%",
                frozen_pair(v),
            ]
        )
    s15_rows.append(
        [
            "Self-centered $\\Delta\\tilde D_{\\mathrm{E-reg}}$ (odd/even)$^*$"
            if not zh
            else "自中心化 $\\Delta\\tilde D_{\\mathrm{E-reg}}$（奇偶折半）$^*$",
            f"{oe_self['auc']:.4f}",
            f"{oe_self['eer_pct']:.2f}%",
            f"{oe_self['within_family_eer_pct']:.2f}%",
            f"{oe_self['top1_pct']:.2f}%",
            frozen_pair(oe_self),
        ]
    )

    s15_headers = (
        ["Metric (71 unseen models, 32 fam.)", "AUC", "All-pairs EER", "Within-fam. EER", "71-way Top-1", "Frozen B3v3 FRR / FAR"]
        if not zh
        else ["统计量（71 未见模型，32 家族）", "AUC", "全配对 EER", "同家族 EER", "71 路 Top-1", "冻结 B3v3 FRR / FAR"]
    )

    # TABLE S16: 187-Model Stealth Canary Gateway Rule Pass-Rate Scale-Up
    s16_specs = [
        ("S4a baseline (2026-11-11)" if not zh else "S4a 基线（2026-11-11）", "S4a_baseline_20m"),
        ("S6d unseen single-day (2026-11-30)" if not zh else "S6d 未见单日队列（2026-11-30）", "S6d_single_day_1130_152m"),
        ("S6b+S6d unseen OpenRouter union" if not zh else "S6b+S6d 未见 OpenRouter 合并", "S6b_plus_S6d_unseen_167m"),
        ("All OpenRouter stealth (S4a $\\cup$ S6)" if not zh else "全 OpenRouter 隐蔽总库（S4a $\\cup$ S6）", "S4a_union_S6_all_187m"),
    ]
    s16_rows = []
    for label, key in s16_specs:
        d = s6b[key]
        c = d["counts"]
        r = d["rates_pct"]
        s16_rows.append(
            [
                label,
                f"{d['n_models']} ({d['n_upstream_providers']})",
                f"{c['total']:,}",
                f"{r['input_unflagged']:.2f}%",
                f"{r['output_unflagged']:.2f}%",
                f"{r['valid_and_unflagged']:.2f}% ({c['valid_and_unflagged']:,}/{c['total']:,})",
            ]
        )
    s16_headers = (
        ["Stealth cohort", "Models (prov.)", "Calls", "Unflagged input", "Unflagged output", "Valid and unflagged"]
        if not zh
        else ["隐蔽金丝雀队列", "模型（上游商）", "调用数", "输入未触发率", "输出未触发率", "有效且未触发"]
    )

    # TABLE S17a: 107-Model Four-Language Cross-Lingual Zero-Shot Matching
    cl = s6c["cross_lingual_zero_shot_energy_reg"]
    pair_order = [
        ("en $\\leftrightarrow$ zh", "en_vs_zh"),
        ("en $\\leftrightarrow$ ru", "en_vs_ru"),
        ("en $\\leftrightarrow$ ar", "en_vs_ar"),
        ("zh $\\leftrightarrow$ ru", "zh_vs_ru"),
        ("zh $\\leftrightarrow$ ar", "zh_vs_ar"),
        ("ru $\\leftrightarrow$ ar", "ru_vs_ar"),
    ]
    s17a_rows = []
    for label, key in pair_order:
        v = cl[key]
        s17a_rows.append(
            [
                label,
                f"{v['auc']:.4f}",
                f"{v['eer_pct']:.2f}%",
                f"{v['top1_pct']:.2f}%",
                f"{v['same_model_mean']:.4f}",
                f"{v['diff_model_mean']:.4f}",
            ]
        )
    s17a_headers = (
        ["Cross-lingual pair (N=107, 10 tasks)", "AUC", "EER", "107-way Top-1", "Same-model mean", "Diff.-model mean"]
        if not zh
        else ["跨语种配对（107 模型，10 题）", "AUC", "EER", "107 路 Top-1", "同模型均值", "异模型均值"]
    )

    # TABLE S17b: 189-Model Commercial Broker Routing & Mandatory Reasoning Telemetry
    s17b_specs = [
        ("S6a en/zh shards (11-26)" if not zh else "S6a 中英分片（11-26）", "S6a_shards_1126"),
        ("S6c 4-lang extension (11-30)" if not zh else "S6c 四语扩展（11-30）", "S6c_4lang_1130"),
        ("S6d stealth extension (11-30)" if not zh else "S6d 隐蔽扩展（11-30）", "S6d_stealth_1130"),
        ("S6 union (all 6 logs)" if not zh else "S6 全量合并（6 份日志）", "S6_union_all"),
    ]
    s17b_rows = []
    for label, key in s17b_specs:
        t = s6d[key]
        s17b_rows.append(
            [
                label,
                f"{t['models']} / {t['calls']:,}",
                str(t["unique_upstream_providers"]),
                f"{t['models_with_multi_provider_lb']} ({t['models_with_multi_provider_lb_pct']:.1f}%)",
                f"{t['models_emitting_reasoning']} ({t['rows_emitting_reasoning_pct']:.2f}%)",
                f"{t['median_output_tokens']:.0f} / {t['p90_output_tokens']:.0f} ({t['median_reasoning_tokens_when_present']:.0f})",
            ]
        )
    s17b_headers = (
        ["S6 slice", "Models / calls", "Providers", "Multi-prov. LB", "Reasoning models (rows)", "Out tok med/p90 (reas. med)"]
        if not zh
        else ["S6 子切片", "模型 / 调用数", "上游商数", "多商负载均衡", "含推理模型（行占比）", "输出 tok 中位/p90（推理中位）"]
    )

    return {
        "S6_TABLE_71m_3v3": _table(s15_headers, s15_rows),
        "S6_TABLE_stealth_gateway": _table(s16_headers, s16_rows),
        "S6_TABLE_crosslingual": _table(s17a_headers, s17a_rows),
        "S6_TABLE_telemetry": _table(s17b_headers, s17b_rows),
    }


def sync_doc(path: Path, tables: dict[str, str], check: bool) -> list[str]:
    text = path.read_text(encoding="utf-8")
    updated = text
    changed = []
    for name, block in tables.items():
        pat = re.compile(rf"(<!-- {re.escape(name)} -->\n)(.*?)(\n<!-- /{re.escape(name)} -->)", re.S)
        m = pat.search(updated)
        if not m:
            continue
        if m.group(2) != block:
            changed.append(f"{path.name}:{name}")
            updated = pat.sub(lambda mm: mm.group(1) + block + mm.group(3), updated, count=1)
    if not check and updated != text:
        path.write_text(updated, encoding="utf-8")
    return changed


def main() -> None:
    check = "--check" in sys.argv
    en_tables = render_tables(zh=False)
    zh_tables = render_tables(zh=True)
    changed = []
    for doc_name, tables in (
        ("SUPPLEMENT_EN.md", en_tables),
        ("SUPPLEMENT_ZH.md", zh_tables),
    ):
        changed.extend(sync_doc(ROOT / "paper" / doc_name, tables, check=check))
    if check and changed:
        raise SystemExit(f"Out-of-sync S6 tables: {', '.join(changed)}")
    print(json.dumps({"status": "ok", "mode": "check" if check else "write", "changed": changed}, indent=2))


if __name__ == "__main__":
    main()
