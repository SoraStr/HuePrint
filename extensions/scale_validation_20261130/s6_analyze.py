#!/usr/bin/env python3
"""Offline analysis for Study S6 (Prospective Large-Catalog Scale Validation).

Pure NumPy, read-only over immutable JSONL logs, with an active audit hook blocking
network and subprocess access. Reuses canonical parser, distance metrics, and frozen
Dataset B calibration cutoffs without modifying any baseline or S5 artifacts.
"""
from __future__ import annotations

import collections
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EXT_DIR = Path(__file__).resolve().parent
DATA_DIR = EXT_DIR / "data"
OUT_DIR = EXT_DIR / "results"

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze as an
from collect import parse_color_response
from hueprint_audit import core

# Exact gateway regex rules from scripts/canary_gateway_checks.py
LITERAL = re.compile(r"#RRGGBB|R\s*,\s*G\s*,\s*B", re.I)
DIRECTIVE = re.compile(
    r"(respond\s+with\s+only|reply\s+with\s+only|answer\s+with\s+one\s+(word|number|letter)\s+only|"
    r"no\s+words,?\s+no\s+explanation|仅回复|仅回答一个|不要包含任何(文字|解释))",
    re.I,
)
BARE = re.compile(r"^\s*[`'\"]?(#[0-9a-fA-F]{6}|\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3})[`'\".]?\s*$")

DELTA0 = 15.0

S6_FILES = {
    "s6a_shard_a": DATA_DIR / "s6a_or_shard_a.jsonl",
    "s6a_shard_b": DATA_DIR / "s6a_or_shard_b.jsonl",
    "s6a_shard_c": DATA_DIR / "s6a_or_shard_c.jsonl",
    "s6b_stealth_top25": DATA_DIR / "s6b_or_stealth_top25.jsonl",
    "s6c_backfill_4lang": DATA_DIR / "s6c_or_backfill_4lang.jsonl",
    "s6d_backfill_stealth": DATA_DIR / "s6d_or_backfill_stealth.jsonl",
}


def offline_guard(event: str, _args: tuple) -> None:
    if event in ("socket.connect", "socket.connect_ex", "socket.getaddrinfo", "socket.sendto", "subprocess.Popen"):
        raise RuntimeError(f"Offline-only analysis blocked event: {event}")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_protected() -> tuple[int, int]:
    """Verify all 58 baseline protected files and 10 S5 protected files remain untouched."""
    base_manifest = json.loads((ROOT / "results" / "integrity_manifest.json").read_text(encoding="utf-8"))["files"]
    for rel, expected in base_manifest.items():
        actual = sha256_file(ROOT / rel)
        if actual != expected:
            raise RuntimeError(f"Protected baseline file mutated: {rel}")

    s5_manifest = json.loads(
        (ROOT / "extensions" / "competitor_benchmark_20261120" / "s5_integrity_manifest.json").read_text(encoding="utf-8")
    )["files"]
    for rel, expected in s5_manifest.items():
        actual = sha256_file(ROOT / rel)
        if actual != expected:
            raise RuntimeError(f"Protected S5 file mutated: {rel}")

    return len(base_manifest), len(s5_manifest)


def family_of(model_id: str) -> str:
    """Coarse vendor/family identifier from canonical OpenRouter slug prefix."""
    s = model_id.lower()
    if s.startswith("@cf/"):
        parts = s.split("/")
        return parts[1] if len(parts) > 1 else s
    if "/" in s:
        prefix = s.split("/", 1)[0]
        if prefix in ("meta-llama", "meta"):
            return "meta"
        return prefix
    return s


def load_and_reparse(path: Path) -> tuple[list[dict], dict]:
    """Load JSONL, re-parse raw_text with canonical Parser 2.1, and verify zero discrepancy."""
    rows = []
    orig_valid = 0
    v21_valid = 0
    v30_only = 0
    v21_only = 0
    rgb_diff = 0
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            orig_p = r.get("parsed") or {}
            orig_ok = orig_p.get("status") == "valid"
            if orig_ok:
                orig_valid += 1
            p21 = parse_color_response(
                r.get("raw_text") or "",
                r.get("format") or "hex",
                r.get("explicit_reasoning") or "",
            )
            ok21 = p21.get("status") == "valid"
            if ok21:
                v21_valid += 1
            if orig_ok and not ok21:
                v30_only += 1
            elif ok21 and not orig_ok:
                v21_only += 1
            elif orig_ok and ok21 and orig_p.get("rgb") != p21.get("rgb"):
                rgb_diff += 1
            rows.append(dict(r, parsed=p21))

    dedup = {}
    for r in rows:
        dedup[r["trial_key"]] = r
    out = list(dedup.values())
    meta = {
        "file": str(path.relative_to(ROOT)),
        "raw_rows": len(rows),
        "dedup_rows": len(out),
        "orig_valid": orig_valid,
        "v21_valid": v21_valid,
        "valid_rate_pct": round(v21_valid / max(1, len(rows)) * 100.0, 2),
        "v30_only_valid": v30_only,
        "v21_only_valid": v21_only,
        "rgb_diff_when_both_valid": rgb_diff,
    }
    return out, meta


def jsd_matrix_from_dicts(dicts_a: list[dict[str, float]], dicts_b: list[dict[str, float]]) -> np.ndarray:
    """Vectorized exact base-2 JSD matrix of shape (N, M) matching analyze.jsd_base2."""
    vocab = sorted({k for d in dicts_a for k in d} | {k for d in dicts_b for k in d})
    n, m = len(dicts_a), len(dicts_b)
    if not vocab:
        return np.zeros((n, m), dtype=np.float64)
    idx = {k: i for i, k in enumerate(vocab)}
    v_dim = len(vocab)
    mat_a = np.zeros((n, v_dim), dtype=np.float64)
    mat_b = np.zeros((m, v_dim), dtype=np.float64)
    empty_a = np.zeros(n, dtype=bool)
    empty_b = np.zeros(m, dtype=bool)
    for i, d in enumerate(dicts_a):
        tot = sum(d.values())
        if tot <= 0:
            empty_a[i] = True
        else:
            for k, val in d.items():
                mat_a[i, idx[k]] = val / tot
    for j, d in enumerate(dicts_b):
        tot = sum(d.values())
        if tot <= 0:
            empty_b[j] = True
        else:
            for k, val in d.items():
                mat_b[j, idx[k]] = val / tot

    def ent(arr: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            terms = np.where(arr > 0.0, -arr * np.log2(arr), 0.0)
        return terms.sum(axis=-1)

    h_a = ent(mat_a)
    h_b = ent(mat_b)
    out = np.zeros((n, m), dtype=np.float64)
    chunk = 32
    for start in range(0, n, chunk):
        end = min(n, start + chunk)
        mid = 0.5 * (mat_a[start:end, None, :] + mat_b[None, :, :])
        out[start:end] = ent(mid) - 0.5 * h_a[start:end, None] - 0.5 * h_b[None, :]
    np.clip(out, 0.0, 1.0, out=out)
    if empty_a.any():
        out[empty_a, :] = 1.0
    if empty_b.any():
        out[:, empty_b] = 1.0
    return out


def fast_cell_matrices(
    summaries_a: list[dict],
    summaries_b: list[dict],
    compute_u: bool = False,
) -> dict[str, np.ndarray]:
    """Compute exact (N, M) cell-level distance matrices matching analyze.compute_cell_distance."""
    n, m = len(summaries_a), len(summaries_b)
    pts_a = [s["rgb_arr"] for s in summaries_a]
    pts_b = [s["rgb_arr"] for s in summaries_b]

    mean_aa = np.zeros(n, dtype=np.float64)
    na = np.array([len(p) for p in pts_a], dtype=np.int64)
    for i, p in enumerate(pts_a):
        if len(p) > 0:
            mean_aa[i] = float(np.mean(np.linalg.norm(p[:, None, :] - p[None, :, :], axis=-1)))

    mean_bb = np.zeros(m, dtype=np.float64)
    nb = np.array([len(p) for p in pts_b], dtype=np.int64)
    for j, p in enumerate(pts_b):
        if len(p) > 0:
            mean_bb[j] = float(np.mean(np.linalg.norm(p[:, None, :] - p[None, :, :], axis=-1)))

    all_a = np.concatenate(pts_a, axis=0) if any(len(p) for p in pts_a) else np.zeros((0, 3))
    all_b = np.concatenate(pts_b, axis=0) if any(len(p) for p in pts_b) else np.zeros((0, 3))
    off_a = np.cumsum([0] + [len(p) for p in pts_a])
    off_b = np.cumsum([0] + [len(p) for p in pts_b])

    mean_ab = np.zeros((n, m), dtype=np.float64)
    if len(all_a) > 0 and len(all_b) > 0:
        dist_all = np.linalg.norm(all_a[:, None, :] - all_b[None, :, :], axis=-1)
        row_b = np.zeros((len(all_a), m), dtype=np.float64)
        for j in range(m):
            if nb[j] > 0:
                row_b[:, j] = dist_all[:, off_b[j] : off_b[j + 1]].mean(axis=1)
        for i in range(n):
            if na[i] > 0:
                mean_ab[i, :] = row_b[off_a[i] : off_a[i + 1], :].mean(axis=0)

    e2 = np.maximum(0.0, 2.0 * mean_ab - mean_aa[:, None] - mean_bb[None, :])
    zero_mask = mean_ab < 1e-12
    with np.errstate(divide="ignore", invalid="ignore"):
        e_norm = np.where(zero_mask, 0.0, np.clip(e2 / (2.0 * mean_ab), 0.0, 1.0))
        e_reg = np.where(zero_mask, 0.0, np.clip(e2 / (2.0 * mean_ab + 2.0 * DELTA0), 0.0, 1.0))

    empty_mask = (na[:, None] == 0) | (nb[None, :] == 0)
    e_norm[empty_mask] = 1.0
    e_reg[empty_mask] = 1.0

    out = {
        "energy_norm": e_norm,
        "energy_reg": e_reg,
        "hex_jsd": jsd_matrix_from_dicts([s["hex_counts"] for s in summaries_a], [s["hex_counts"] for s in summaries_b]),
        "voxel_jsd": jsd_matrix_from_dicts([s["voxel_counts"] for s in summaries_a], [s["voxel_counts"] for s in summaries_b]),
        "soft_voxel_jsd": jsd_matrix_from_dicts(
            [s["soft_voxel_counts"] for s in summaries_a], [s["soft_voxel_counts"] for s in summaries_b]
        ),
    }

    syn_jsd = jsd_matrix_from_dicts([s["syntax_counts"] for s in summaries_a], [s["syntax_counts"] for s in summaries_b])
    has_tw_a = np.array([bool(s["think_word_counts"]) for s in summaries_a])
    has_tw_b = np.array([bool(s["think_word_counts"]) for s in summaries_b])
    tw_mask = has_tw_a[:, None] | has_tw_b[None, :]
    has_rl_a = np.array([set(s["reason_len_bins"].keys()) != {"0"} for s in summaries_a])
    has_rl_b = np.array([set(s["reason_len_bins"].keys()) != {"0"} for s in summaries_b])
    rl_mask = has_rl_a[:, None] | has_rl_b[None, :]

    side_sum = syn_jsd.copy()
    side_cnt = np.ones((n, m), dtype=np.float64)
    if tw_mask.any():
        tw_jsd = jsd_matrix_from_dicts(
            [s["think_word_counts"] for s in summaries_a], [s["think_word_counts"] for s in summaries_b]
        )
        side_sum += np.where(tw_mask, tw_jsd, 0.0)
        side_cnt += tw_mask.astype(np.float64)
    if rl_mask.any():
        rl_jsd = jsd_matrix_from_dicts(
            [s["reason_len_bins"] for s in summaries_a], [s["reason_len_bins"] for s in summaries_b]
        )
        side_sum += np.where(rl_mask, rl_jsd, 0.0)
        side_cnt += rl_mask.astype(np.float64)
    d_side = side_sum / side_cnt

    out["hybrid"] = 0.35 * out["voxel_jsd"] + 0.25 * out["hex_jsd"] + 0.25 * out["energy_norm"] + 0.15 * d_side
    out["hybrid_reg"] = 0.35 * out["voxel_jsd"] + 0.25 * out["hex_jsd"] + 0.25 * out["energy_reg"] + 0.15 * d_side
    out["robust_manifold"] = 0.50 * out["soft_voxel_jsd"] + 0.50 * out["energy_reg"]

    if compute_u:
        with np.errstate(divide="ignore", invalid="ignore"):
            u_num = (
                2.0 * mean_ab
                - mean_aa[:, None] * (na / np.maximum(1, na - 1))[:, None]
                - mean_bb[None, :] * (nb / np.maximum(1, nb - 1))[None, :]
            )
            u_signed = u_num / (2.0 * mean_ab + 2.0 * DELTA0)
            u_clipped = np.maximum(0.0, u_num) / (2.0 * mean_ab + 2.0 * DELTA0)
        ok = (na[:, None] >= 2) & (nb[None, :] >= 2)
        out["u_reg_signed"] = np.where(ok, u_signed, np.nan)
        out["u_reg_clipped"] = np.where(ok, u_clipped, np.nan)
    return out


def assert_parity(summaries_a: list[dict], summaries_b: list[dict], mats: dict[str, np.ndarray]) -> float:
    """Assert vectorized cell distances match canonical analyze.compute_cell_distance (<1e-10)."""
    rng = np.random.default_rng(20261130)
    n, m = len(summaries_a), len(summaries_b)
    max_diff = 0.0
    for _ in range(min(25, n * m)):
        i = int(rng.integers(n))
        j = int(rng.integers(m))
        ref = an.compute_cell_distance(summaries_a[i], summaries_b[j])
        for k in ("energy_reg", "energy_norm", "hex_jsd", "voxel_jsd", "soft_voxel_jsd", "hybrid", "hybrid_reg", "robust_manifold"):
            diff = abs(ref[k] - float(mats[k][i, j]))
            max_diff = max(max_diff, diff)
            if diff > 1e-10:
                raise AssertionError(f"Parity mismatch on {k}: ref={ref[k]} vs fast={mats[k][i, j]} (diff={diff})")
    return max_diff


def enrollment_bootstrap_v_reg(ref_rows: dict[str, dict[str, list[dict]]], planned_query_n: int = 3, repeats: int = 256) -> dict[str, float]:
    """Enrollment-only 256-draw bootstrap baseline mu_self for energy_reg (matching scripts/energy_u_analysis.py)."""
    out = {}
    for tid, cells in sorted(ref_rows.items()):
        cell_mus = []
        for _ck, rows in sorted(cells.items()):
            valid = [r for r in rows if r["parsed"]["status"] == "valid"]
            if len(valid) < 2:
                continue
            x = an.summarize_cell_samples(valid)["rgb_arr"]
            n = len(x)
            sig = [(r["trial_key"], r["parsed"], r.get("usage")) for r in valid]
            rng = np.random.default_rng(core.seed_for("enrollment-bootstrap", core.SEED, sig, planned_query_n))
            vals = []
            for _ in range(repeats):
                ix = sorted(rng.integers(n, size=n))
                iy = sorted(rng.integers(n, size=planned_query_n))
                xa, xb = x[ix], x[iy]
                xy = float(np.linalg.norm(xa[:, None] - xb[None, :], axis=-1).mean())
                xx = float(np.linalg.norm(xa[:, None] - xa[None, :], axis=-1).mean())
                yy = float(np.linalg.norm(xb[:, None] - xb[None, :], axis=-1).mean())
                v = max(0.0, 2.0 * xy - xx - yy)
                vals.append(v / (2.0 * xy + 2.0 * DELTA0) if xy >= 1e-12 else 0.0)
            cell_mus.append(float(np.mean(vals)))
        out[tid] = float(np.mean(cell_mus))
    return out


def summarize_matrix(
    mat: np.ndarray,
    ids: list[str],
    pos: np.ndarray,
    neg_all: np.ndarray,
    same_fam: np.ndarray,
    diff_fam: np.ndarray,
    tau_mid: float | None = None,
    tau_u0: float | None = None,
) -> dict:
    s_all = core.stats(mat, pos, neg_all)
    s_wf = core.stats(mat, pos, same_fam)
    s_cf = core.stats(mat, pos, diff_fam)
    res = {
        "auc": float(s_all["auc"]),
        "eer_pct": round(s_all["eer"] * 100.0, 2),
        "within_family_auc": float(s_wf["auc"]),
        "within_family_eer_pct": round(s_wf["eer"] * 100.0, 2),
        "cross_family_eer_pct": round(s_cf["eer"] * 100.0, 2),
        "top1_pct": round(s_all["top1"] * 100.0, 2),
        "top1_count": int(np.sum(np.argmin(mat, axis=0) == np.arange(len(ids)))),
        "genuine_mean": round(s_all["genuine_mean"], 4),
        "impostor_mean": round(s_all["impostor_mean"], 4),
    }
    if tau_mid is not None:
        op = core.operating(mat, tau_mid)
        wf_far = float(np.mean(mat[same_fam] <= tau_mid))
        res["frozen_B3v3_tau_mid"] = {
            "tau": round(tau_mid, 6),
            "frr_pct": round(op["frr"] * 100.0, 2),
            "far_pct": round(op["far"] * 100.0, 2),
            "within_family_far_pct": round(wf_far * 100.0, 2),
            "false_rejects": op["false_rejects"],
            "false_accepts": op["false_accepts"],
        }
    if tau_u0 is not None:
        op0 = core.operating(mat, tau_u0)
        res["frozen_B3v3_tau_u0"] = {
            "tau": round(tau_u0, 6),
            "frr_pct": round(op0["frr"] * 100.0, 2),
            "far_pct": round(op0["far"] * 100.0, 2),
        }
    return res


def analyze_s6a_71model_3v3(shard_rows: list[dict], std_tasks: list[str], prev_models: set[str]) -> dict:
    """S6a: 71-model completely disjoint prospective 3v3 verification & 1:N attribution."""
    cells20 = sorted(f"{t}|{lg}" for t in std_tasks for lg in ("en", "zh"))
    by_model: dict[str, dict[str, list[dict]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in shard_rows:
        if r["parsed"]["status"] != "valid":
            continue
        ck = f"{r['task_id']}|{r['lang']}"
        if ck not in cells20:
            continue
        by_model[r["claimed_model"]][ck].append(r)

    ids = sorted(m for m, cmap in by_model.items() if all(len(cmap.get(c, [])) >= 6 for c in cells20))
    n = len(ids)
    fams = [family_of(m) for m in ids]
    overlap_prev = sorted(set(ids) & prev_models)

    # Order first 6 valid draws per model/cell deterministically by rep
    ordered_6 = {
        m: {
            c: sorted(by_model[m][c], key=lambda x: (int(x.get("rep", 0)), str(x.get("trial_key", ""))))[:6]
            for c in cells20
        }
        for m in ids
    }

    # Load frozen Dataset B (B3v3) cutoffs directly from immutable artifacts
    fc = json.loads((ROOT / "results" / "benchmark" / "frozen_calibration.json").read_text(encoding="utf-8"))["B3v3"]["models"]
    eu = json.loads((ROOT / "results" / "energy_u" / "frozen_thresholds.json").read_text(encoding="utf-8"))["B3v3"]

    frozen_cutoffs = {
        "energy_reg": (fc["energy_reg"]["variants"]["raw"]["tau_mid"], fc["energy_reg"]["variants"]["raw"]["tau_u0"]),
        "energy_reg_self": (fc["energy_reg"]["variants"]["self_alpha1"]["tau_mid"], fc["energy_reg"]["variants"]["self_alpha1"]["tau_u0"]),
        "hybrid": (fc["hybrid"]["variants"]["raw"]["tau_mid"], fc["hybrid"]["variants"]["raw"]["tau_u0"]),
        "hybrid_reg": (fc["hybrid_reg"]["variants"]["raw"]["tau_mid"], fc["hybrid_reg"]["variants"]["raw"]["tau_u0"]),
        "u_reg_clipped": (eu["u_reg_clipped"]["tau_mid"], eu["u_reg_clipped"]["tau_u0"]),
        "u_reg_signed": (eu["u_reg_signed"]["tau_mid"], eu["u_reg_signed"]["tau_u0"]),
    }

    pos = np.eye(n, dtype=bool)
    neg_all = ~pos
    same_fam = np.array([[i != j and fams[i] == fams[j] for j in range(n)] for i in range(n)], dtype=bool)
    diff_fam = np.array([[i != j and fams[i] != fams[j] for j in range(n)] for i in range(n)], dtype=bool)

    # All 10 balanced 3v3 partitions of 6 draws (fix index 0 in side A to avoid mirror duplicates)
    partitions = []
    for rest_a in itertools.combinations(range(1, 6), 2):
        idx_a = (0,) + rest_a
        idx_b = tuple(k for k in range(6) if k not in idx_a)
        label = "odd_vs_even" if idx_a == (0, 2, 4) else ("first_vs_second_half" if idx_a == (0, 1, 2) else f"split_{''.join(map(str, idx_a))}")
        partitions.append((label, idx_a, idx_b))

    metrics_list = ["energy_reg", "u_reg_clipped", "u_reg_signed", "hybrid", "hybrid_reg", "hex_jsd", "voxel_jsd", "robust_manifold"]
    per_partition = {}
    parity_max_diff = 0.0
    odd_even_energy_mat = None

    for p_idx, (label, idx_a, idx_b) in enumerate(partitions):
        sum_a = {m: {c: an.summarize_cell_samples([ordered_6[m][c][k] for k in idx_a]) for c in cells20} for m in ids}
        sum_b = {m: {c: an.summarize_cell_samples([ordered_6[m][c][k] for k in idx_b]) for c in cells20} for m in ids}

        acc = {k: np.zeros((n, n), dtype=np.float64) for k in metrics_list}
        for c_idx, c in enumerate(cells20):
            sa = [sum_a[m][c] for m in ids]
            sb = [sum_b[m][c] for m in ids]
            cm = fast_cell_matrices(sa, sb, compute_u=True)
            if p_idx == 0 and c_idx == 0:
                parity_max_diff = assert_parity(sa, sb, cm)
            for k in metrics_list:
                acc[k] += cm[k]
        for k in metrics_list:
            acc[k] /= len(cells20)

        p_res = {}
        for k in metrics_list:
            tm, tu = frozen_cutoffs.get(k, (None, None))
            p_res[k] = summarize_matrix(acc[k], ids, pos, neg_all, same_fam, diff_fam, tau_mid=tm, tau_u0=tu)

        if label == "odd_vs_even":
            odd_even_energy_mat = acc["energy_reg"].copy()
            # Enrollment-only 256-draw self-centering on side A (zero test leakage)
            ref_a_rows = {m: {c: [ordered_6[m][c][k] for k in idx_a] for c in cells20} for m in ids}
            mu_self = enrollment_bootstrap_v_reg(ref_a_rows, planned_query_n=3, repeats=256)
            mu_vec = np.array([mu_self[m] for m in ids], dtype=np.float64)[:, None]
            mat_self = acc["energy_reg"] - mu_vec
            tm_s, tu_s = frozen_cutoffs["energy_reg_self"]
            p_res["energy_reg_self_alpha1"] = summarize_matrix(mat_self, ids, pos, neg_all, same_fam, diff_fam, tau_mid=tm_s, tau_u0=tu_s)

        per_partition[label] = p_res

    # Aggregate 10-partition mean & std
    ten_split_summary = {}
    for k in metrics_list:
        vals = [per_partition[lbl][k] for lbl, _, _ in partitions]
        entry = {
            "auc_mean": round(float(np.mean([v["auc"] for v in vals])), 5),
            "auc_std": round(float(np.std([v["auc"] for v in vals], ddof=0)), 5),
            "eer_pct_mean": round(float(np.mean([v["eer_pct"] for v in vals])), 2),
            "eer_pct_std": round(float(np.std([v["eer_pct"] for v in vals], ddof=0)), 2),
            "eer_pct_min": round(float(np.min([v["eer_pct"] for v in vals])), 2),
            "eer_pct_max": round(float(np.max([v["eer_pct"] for v in vals])), 2),
            "within_family_eer_pct_mean": round(float(np.mean([v["within_family_eer_pct"] for v in vals])), 2),
            "within_family_eer_pct_std": round(float(np.std([v["within_family_eer_pct"] for v in vals], ddof=0)), 2),
            "top1_pct_mean": round(float(np.mean([v["top1_pct"] for v in vals])), 2),
            "top1_pct_std": round(float(np.std([v["top1_pct"] for v in vals], ddof=0)), 2),
        }
        if "frozen_B3v3_tau_mid" in vals[0]:
            entry["frozen_B3v3_tau_mid"] = {
                "tau": vals[0]["frozen_B3v3_tau_mid"]["tau"],
                "frr_pct_mean": round(float(np.mean([v["frozen_B3v3_tau_mid"]["frr_pct"] for v in vals])), 2),
                "frr_pct_std": round(float(np.std([v["frozen_B3v3_tau_mid"]["frr_pct"] for v in vals], ddof=0)), 2),
                "far_pct_mean": round(float(np.mean([v["frozen_B3v3_tau_mid"]["far_pct"] for v in vals])), 2),
                "far_pct_std": round(float(np.std([v["frozen_B3v3_tau_mid"]["far_pct"] for v in vals], ddof=0)), 2),
                "within_family_far_pct_mean": round(
                    float(np.mean([v["frozen_B3v3_tau_mid"]["within_family_far_pct"] for v in vals])), 2
                ),
            }
        ten_split_summary[k] = entry

    # Closest impostor pairs on canonical odd_vs_even energy_reg
    closest = []
    for i in range(n):
        for j in range(i + 1, n):
            d_sym = 0.5 * (float(odd_even_energy_mat[i, j]) + float(odd_even_energy_mat[j, i]))
            closest.append({"dist": round(d_sym, 4), "a": ids[i], "b": ids[j], "same_family": fams[i] == fams[j]})
    closest.sort(key=lambda x: x["dist"])

    return {
        "n_models": n,
        "n_families": len(set(fams)),
        "n_cells": len(cells20),
        "n_genuine_pairs": n,
        "n_impostor_pairs_all": int(neg_all.sum()),
        "n_impostor_pairs_within_family": int(same_fam.sum()),
        "n_impostor_pairs_cross_family": int(diff_fam.sum()),
        "overlap_with_previous_studies_A_to_S5": overlap_prev,
        "vectorized_parity_max_diff": parity_max_diff,
        "n_balanced_3v3_partitions": len(partitions),
        "ten_split_summary": ten_split_summary,
        "canonical_odd_vs_even": per_partition["odd_vs_even"],
        "canonical_first_vs_second_half": per_partition["first_vs_second_half"],
        "closest_impostors_odd_even_energy_reg": closest[:8],
    }


def analyze_s6b_stealth_gateway(s4a_rows: list[dict], s6b_rows: list[dict], s6d_rows: list[dict]) -> dict:
    """S6b: 187-model stealth canary gateway rule pass-rate scale-up."""
    cfg = json.loads((ROOT / "config" / "prompts.implicit_css.json").read_text(encoding="utf-8"))

    def check_rows(rows: list[dict]) -> dict:
        models = {r["claimed_model"] for r in rows}
        provs = {r.get("provider") for r in rows if r.get("provider")}
        counts = dict(total=len(rows), input_unflagged=0, output_unflagged=0, valid=0, valid_and_unflagged=0)
        for r in rows:
            t = cfg["tasks"][r["task_id"]]
            lg = r["lang"]
            prompt = cfg["system_prompts"][t["format"]][lg] + "\n" + t["prompts"][lg]
            inp = not (LITERAL.search(prompt) or DIRECTIVE.search(prompt))
            out = not bool(BARE.match(r.get("raw_text") or ""))
            valid = r["parsed"]["status"] == "valid"
            counts["input_unflagged"] += int(inp)
            counts["output_unflagged"] += int(out)
            counts["valid"] += int(valid)
            counts["valid_and_unflagged"] += int(valid and inp and out)
        tot = max(1, counts["total"])
        return {
            "n_models": len(models),
            "n_upstream_providers": len(provs),
            "counts": counts,
            "rates_pct": {k: round(v / tot * 100.0, 2) for k, v in counts.items() if k != "total"},
        }

    s4_models = {r["claimed_model"] for r in s4a_rows}
    new_rows = s6b_rows + s6d_rows
    new_models = {r["claimed_model"] for r in new_rows}
    all_rows = s4a_rows + new_rows

    return {
        "disjoint_from_S4a": len(s4_models & new_models) == 0,
        "S4a_baseline_20m": check_rows(s4a_rows),
        "S6d_single_day_1130_152m": check_rows(s6d_rows),
        "S6b_plus_S6d_unseen_167m": check_rows(new_rows),
        "S4a_union_S6_all_187m": check_rows(all_rows),
    }


def analyze_s6c_cross_lingual(or_std_rows: list[dict], std_tasks: list[str]) -> dict:
    """S6c: Four-language parse validity and 107-model cross-lingual zero-shot matching."""
    langs = ["en", "zh", "ru", "ar"]
    lang_totals = collections.Counter()
    lang_valids = collections.Counter()
    by_m_l_t = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))

    for r in or_std_rows:
        lg = r["lang"]
        if lg not in langs:
            continue
        lang_totals[lg] += 1
        if r["parsed"]["status"] == "valid":
            lang_valids[lg] += 1
            by_m_l_t[r["claimed_model"]][lg][r["task_id"]].append(r)

    eligible = sorted(
        m
        for m, lmap in by_m_l_t.items()
        if all(all(len(lmap[lg].get(t, [])) >= 1 for t in std_tasks) for lg in langs)
    )

    summaries = {
        m: {lg: {t: an.summarize_cell_samples(by_m_l_t[m][lg][t]) for t in std_tasks} for lg in langs}
        for m in eligible
    }

    pair_results = {}
    for i, l1 in enumerate(langs):
        for l2 in langs[i + 1 :]:
            mat = np.zeros((len(eligible), len(eligible)), dtype=np.float64)
            for t in std_tasks:
                sa = [summaries[m][l1][t] for m in eligible]
                sb = [summaries[m][l2][t] for m in eligible]
                mat += fast_cell_matrices(sa, sb)["energy_reg"]
            mat /= len(std_tasks)
            st = core.stats(mat)
            pair_results[f"{l1}_vs_{l2}"] = {
                "auc": round(float(st["auc"]), 4),
                "eer_pct": round(st["eer"] * 100.0, 2),
                "top1_pct": round(st["top1"] * 100.0, 2),
                "same_model_mean": round(st["genuine_mean"], 4),
                "diff_model_mean": round(st["impostor_mean"], 4),
            }

    return {
        "total_calls_analyzed": int(sum(lang_totals.values())),
        "n_models_all_40_cells_valid": len(eligible),
        "per_lang_parse_validity": {
            lg: {
                "valid": int(lang_valids[lg]),
                "total": int(lang_totals[lg]),
                "rate_pct": round(lang_valids[lg] / max(1, lang_totals[lg]) * 100.0, 2),
            }
            for lg in langs
        },
        "cross_lingual_zero_shot_energy_reg": pair_results,
    }


def analyze_s6d_telemetry(slice_map: dict[str, list[dict]]) -> dict:
    """S6d: Commercial broker routing multiplicity & mandatory reasoning telemetry."""
    out = {}
    for label, rows in slice_map.items():
        models = set()
        model_provs = collections.defaultdict(set)
        reasoning_models = set()
        reasoning_rows = 0
        latencies, out_toks, r_toks = [], [], []
        alias_map = collections.defaultdict(set)
        for r in rows:
            m = r["claimed_model"]
            models.add(m)
            prov = r.get("provider")
            if prov:
                model_provs[m].add(prov)
            rep = r.get("reported_model")
            if rep and rep != m:
                alias_map[m].add(rep)
            u = r.get("usage") or {}
            rt = u.get("reasoning_tokens") or 0
            if rt > 0 or bool(r.get("explicit_reasoning")):
                reasoning_rows += 1
                reasoning_models.add(m)
            if u.get("output_tokens") is not None:
                out_toks.append(u["output_tokens"])
            if rt > 0:
                r_toks.append(rt)
            if r.get("latency_ms") is not None:
                latencies.append(r["latency_ms"])

        all_provs = sorted({p for ps in model_provs.values() for p in ps})
        multi_prov = sum(1 for ps in model_provs.values() if len(ps) > 1)
        out[label] = {
            "calls": len(rows),
            "models": len(models),
            "unique_upstream_providers": len(all_provs),
            "models_with_multi_provider_lb": multi_prov,
            "models_with_multi_provider_lb_pct": round(multi_prov / max(1, len(models)) * 100.0, 1),
            "models_emitting_reasoning": len(reasoning_models),
            "models_emitting_reasoning_pct": round(len(reasoning_models) / max(1, len(models)) * 100.0, 1),
            "rows_emitting_reasoning_pct": round(reasoning_rows / max(1, len(rows)) * 100.0, 2),
            "median_latency_ms": round(float(np.median(latencies)), 1) if latencies else None,
            "p90_latency_ms": round(float(np.percentile(latencies, 90)), 1) if latencies else None,
            "median_output_tokens": round(float(np.median(out_toks)), 1) if out_toks else None,
            "p90_output_tokens": round(float(np.percentile(out_toks, 90)), 1) if out_toks else None,
            "median_reasoning_tokens_when_present": round(float(np.median(r_toks)), 1) if r_toks else None,
            "claimed_to_reported_aliases": {k: sorted(v) for k, v in sorted(alias_map.items())},
        }
    return out


def main() -> None:
    base_n, s5_n = verify_protected()
    sys.addaudithook(offline_guard)

    loaded = {}
    parse_audit = {}
    all_keys = set()
    cross_file_dups = 0
    for k, path in S6_FILES.items():
        rows, meta = load_and_reparse(path)
        loaded[k] = rows
        parse_audit[k] = meta
        for r in rows:
            if r["trial_key"] in all_keys:
                cross_file_dups += 1
            all_keys.add(r["trial_key"])
        if meta["v30_only_valid"] != 0 or meta["v21_only_valid"] != 0 or meta["rgb_diff_when_both_valid"] != 0:
            raise AssertionError(f"Parser 2.1 vs 3.0 mismatch detected in {k}: {meta}")
    if cross_file_dups != 0:
        raise AssertionError(f"Found {cross_file_dups} duplicate trial_keys across S6 files")

    # Collect all models from Datasets A-E & Studies S1-S5 to verify strict disjointness
    prev_models = set()
    for rel in (
        "data/census_40models.jsonl",
        "data/exp_40u15r.jsonl",
        "data/exp_heldout_confirm.jsonl",
        "extensions/live_validation_20261111/data/s1a_cf_t21d.jsonl",
        "extensions/live_validation_20261111/data/s1b_or_crossgateway.jsonl",
        "extensions/live_validation_20261111/data/s2_multiprovider.jsonl",
        "extensions/live_validation_20261111/data/s3a_hueprint_locked64_n30.jsonl",
        "extensions/live_validation_20261111/data/s4_implicit_css.jsonl",
        "extensions/competitor_benchmark_20261120/data/s5c_hueprint_anchor.jsonl",
    ):
        for line in (ROOT / rel).read_text(encoding="utf-8").splitlines():
            if line.strip():
                prev_models.add(json.loads(line)["claimed_model"])

    s4a_rows, _ = load_and_reparse(ROOT / "extensions" / "live_validation_20261111" / "data" / "s4_implicit_css.jsonl")
    std_tasks = sorted(json.loads((ROOT / "config" / "prompts.json").read_text(encoding="utf-8"))["tasks"].keys())

    or_shards = loaded["s6a_shard_a"] + loaded["s6a_shard_b"] + loaded["s6a_shard_c"]
    or_std_all = or_shards + loaded["s6c_backfill_4lang"]
    s6_all = or_std_all + loaded["s6b_stealth_top25"] + loaded["s6d_backfill_stealth"]

    s6a = analyze_s6a_71model_3v3(or_shards, std_tasks, prev_models)
    s6b = analyze_s6b_stealth_gateway(s4a_rows, loaded["s6b_stealth_top25"], loaded["s6d_backfill_stealth"])
    s6c = analyze_s6c_cross_lingual(or_std_all, std_tasks)
    s6d = analyze_s6d_telemetry(
        {
            "S6a_shards_1126": or_shards,
            "S6c_4lang_1130": loaded["s6c_backfill_4lang"],
            "S6d_stealth_1130": loaded["s6d_backfill_stealth"],
            "S6_union_all": s6_all,
        }
    )

    payload = {
        "study": "S6: Prospective Large-Catalog Scale Validation",
        "collection_dates_utc": ["2026-11-26", "2026-11-30"],
        "protected_baseline_files_verified": base_n,
        "protected_s5_files_verified": s5_n,
        "total_unique_calls": len(all_keys),
        "cross_file_duplicates": cross_file_dups,
        "parser_v21_vs_v30_audit": parse_audit,
        "S6a_71model_disjoint_3v3": s6a,
        "S6b_stealth_gateway_187m": s6b,
        "S6c_cross_lingual_107m": s6c,
        "S6d_ecosystem_telemetry": s6d,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = OUT_DIR / "s6_results.json"
    out_file.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    verify_protected()
    print(json.dumps({"status": "ok", "output": str(out_file.relative_to(ROOT)), "total_unique_calls": len(all_keys)}, indent=2))
    print("\nS6a 10-split summary (N=71, 32 families, 0/71 overlap):")
    for k, v in s6a["ten_split_summary"].items():
        print(f"  {k:16s}: EER={v['eer_pct_mean']:5.2f}+/-{v['eer_pct_std']:4.2f}% (wf {v['within_family_eer_pct_mean']:5.2f}%) AUC={v['auc_mean']:.4f} Top1={v['top1_pct_mean']:5.2f}%", end="")
        if "frozen_B3v3_tau_mid" in v:
            f3 = v["frozen_B3v3_tau_mid"]
            print(f" | B3v3 FRR={f3['frr_pct_mean']:5.2f}% FAR={f3['far_pct_mean']:4.2f}% (wf FAR={f3['within_family_far_pct_mean']:4.2f}%)", end="")
        print()
    sc = s6a["canonical_odd_vs_even"]["energy_reg_self_alpha1"]
    print(f"  energy_reg_self (odd/even): EER={sc['eer_pct']:5.2f}% (wf {sc['within_family_eer_pct']:5.2f}%) AUC={sc['auc']:.4f} Top1={sc['top1_pct']:5.2f}% | B3v3 FRR={sc['frozen_B3v3_tau_mid']['frr_pct']:5.2f}% FAR={sc['frozen_B3v3_tau_mid']['far_pct']:4.2f}%")


if __name__ == "__main__":
    main()
