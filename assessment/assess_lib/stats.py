"""stats.py — các chỉ số thống kê dùng chung (numpy/scipy thuần, không phụ thuộc dự án).

Quy ước: mọi hàm trả NaN (không raise) khi dữ liệu không đủ để tính, để script gọi
quyết định "không kết luận" thay vì crash giữa chừng.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Sequence, Tuple

import numpy as np

NAN = float("nan")


# --------------------------------------------------------------------------- #
# Tiện ích
# --------------------------------------------------------------------------- #
def finite_pair(x: Sequence[float], y: Sequence[float]) -> Tuple[np.ndarray, np.ndarray]:
    a, b = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    m = np.isfinite(a) & np.isfinite(b)
    return a[m], b[m]


def summarize(x: Sequence[float]) -> Dict[str, float]:
    a = np.asarray(x, dtype=float)
    a = a[np.isfinite(a)]
    if len(a) == 0:
        return {k: NAN for k in ("n", "mean", "sd", "min", "p10", "p25", "median", "p75", "p90", "max")}
    q = np.percentile(a, [10, 25, 50, 75, 90])
    return {"n": int(len(a)), "mean": float(a.mean()), "sd": float(a.std(ddof=1)) if len(a) > 1 else NAN,
            "min": float(a.min()), "p10": float(q[0]), "p25": float(q[1]), "median": float(q[2]),
            "p75": float(q[3]), "p90": float(q[4]), "max": float(a.max())}


# --------------------------------------------------------------------------- #
# Bootstrap
# --------------------------------------------------------------------------- #
def bootstrap_ci(stat: Callable[[np.ndarray], float], n_items: int, n_boot: int = 2000,
                 alpha: float = 0.05, seed: int = 0,
                 groups: Optional[Sequence] = None) -> Tuple[float, float, float]:
    """Bootstrap theo CLIP (hoặc theo NHÓM nếu truyền `groups`, ví dụ nhiều clip cùng 1 HLV).

    stat(idx) nhận mảng chỉ số (có lặp) và trả 1 số. Trả (stat gốc, cận dưới, cận trên).
    """
    rng = np.random.default_rng(seed)
    base = float(stat(np.arange(n_items)))
    if n_items < 3:
        return base, NAN, NAN
    if groups is not None:
        g = np.asarray(groups)
        uniq = list(dict.fromkeys(g.tolist()))
        members = {u: np.where(g == u)[0] for u in uniq}
    vals = []
    for _ in range(n_boot):
        if groups is None:
            idx = rng.integers(0, n_items, n_items)
        else:
            pick = rng.integers(0, len(uniq), len(uniq))
            idx = np.concatenate([members[uniq[p]] for p in pick])
        try:
            v = float(stat(idx))
        except Exception:  # noqa: BLE001
            continue
        if np.isfinite(v):
            vals.append(v)
    if len(vals) < max(50, n_boot // 4):
        return base, NAN, NAN
    lo, hi = np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return base, float(lo), float(hi)


def wilson_ci(k: int, n: int, z: float = 1.96) -> Tuple[float, float, float]:
    if n <= 0:
        return NAN, NAN, NAN
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return float(p), float(max(0.0, c - h)), float(min(1.0, c + h))


# --------------------------------------------------------------------------- #
# Agreement
# --------------------------------------------------------------------------- #
def lin_ccc(x: Sequence[float], y: Sequence[float]) -> float:
    """Lin's concordance correlation coefficient (phạt cả lệch trung bình và lệch thang)."""
    a, b = finite_pair(x, y)
    if len(a) < 3:
        return NAN
    mx, my = a.mean(), b.mean()
    vx, vy = a.var(), b.var()                      # ddof=0 theo định nghĩa gốc của Lin
    cov = float(np.mean((a - mx) * (b - my)))
    den = vx + vy + (mx - my) ** 2
    return float(2 * cov / den) if den > 1e-12 else NAN


def bland_altman(sys_score: Sequence[float], ref_score: Sequence[float]) -> Dict[str, float]:
    a, b = finite_pair(sys_score, ref_score)
    if len(a) < 3:
        return {"n": int(len(a)), "bias": NAN, "sd_diff": NAN, "loa_lo": NAN, "loa_hi": NAN,
                "prop_bias_slope": NAN}
    d, m = a - b, (a + b) / 2
    bias, sd = float(d.mean()), float(d.std(ddof=1))
    slope = float(np.polyfit(m, d, 1)[0]) if np.std(m) > 1e-9 else NAN   # sai lệch tỉ lệ (proportional bias)
    return {"n": int(len(a)), "bias": bias, "sd_diff": sd, "loa_lo": bias - 1.96 * sd,
            "loa_hi": bias + 1.96 * sd, "prop_bias_slope": slope}


def error_metrics(sys_score: Sequence[float], ref_score: Sequence[float]) -> Dict[str, float]:
    a, b = finite_pair(sys_score, ref_score)
    if len(a) == 0:
        return {"n": 0, "mae": NAN, "rmse": NAN, "bias": NAN}
    d = a - b
    return {"n": int(len(a)), "mae": float(np.abs(d).mean()), "rmse": float(np.sqrt((d ** 2).mean())),
            "bias": float(d.mean())}


def spearman(x: Sequence[float], y: Sequence[float]) -> Tuple[float, float]:
    from scipy.stats import spearmanr
    a, b = finite_pair(x, y)
    if len(a) < 3 or np.std(a) < 1e-12 or np.std(b) < 1e-12:
        return NAN, NAN
    r, p = spearmanr(a, b)
    return float(r), float(p)


def koo_li_band(lower_ci: float) -> str:
    """Koo & Li (2016): phân loại ICC theo CẬN DƯỚI của khoảng tin cậy 95%."""
    if not np.isfinite(lower_ci):
        return "không kết luận"
    return "kém" if lower_ci < .5 else "trung bình" if lower_ci < .75 else "tốt" if lower_ci < .9 else "xuất sắc"


def icc_matrix(mat: np.ndarray, kind: str = "ICC2_1") -> float:
    from stage5_eval.score_validity_eval import icc
    mat = np.asarray(mat, dtype=float)
    if mat.ndim != 2 or mat.shape[0] < 3 or mat.shape[1] < 2:
        return NAN
    return float(icc(mat, kind))


def icc_with_ci(mat: np.ndarray, kind: str = "ICC2_1", n_boot: int = 2000, seed: int = 0) -> Dict[str, float]:
    mat = np.asarray(mat, dtype=float)
    est, lo, hi = bootstrap_ci(lambda idx: icc_matrix(mat[idx], kind), len(mat), n_boot=n_boot, seed=seed)
    return {"icc": est, "ci_lo": lo, "ci_hi": hi, "band": koo_li_band(lo), "n": int(len(mat)),
            "k": int(mat.shape[1]) if mat.ndim == 2 else 0}


# --------------------------------------------------------------------------- #
# Phân loại nhị phân / ROC
# --------------------------------------------------------------------------- #
def mann_whitney_auc(pos: Sequence[float], neg: Sequence[float]) -> Dict[str, float]:
    """AUC = P(điểm lớp `pos` > điểm lớp `neg`) (+ 0.5*hòa), kèm p-value Mann-Whitney và Cliff's delta."""
    from scipy.stats import mannwhitneyu
    p = np.asarray(pos, dtype=float); p = p[np.isfinite(p)]
    q = np.asarray(neg, dtype=float); q = q[np.isfinite(q)]
    if len(p) < 2 or len(q) < 2:
        return {"auc": NAN, "p_value": NAN, "cliffs_delta": NAN, "n_pos": len(p), "n_neg": len(q)}
    u, pv = mannwhitneyu(p, q, alternative="two-sided")
    auc = float(u / (len(p) * len(q)))
    return {"auc": auc, "p_value": float(pv), "cliffs_delta": 2 * auc - 1, "n_pos": len(p), "n_neg": len(q)}


def auc_boot_ci(pos: Sequence[float], neg: Sequence[float], n_boot: int = 2000, seed: int = 0
                ) -> Tuple[float, float, float]:
    p = np.asarray(pos, dtype=float); p = p[np.isfinite(p)]
    q = np.asarray(neg, dtype=float); q = q[np.isfinite(q)]
    if len(p) < 2 or len(q) < 2:
        return NAN, NAN, NAN
    rng = np.random.default_rng(seed)

    def auc_of(a, b):
        gt = (a[:, None] > b[None, :]).sum() + 0.5 * (a[:, None] == b[None, :]).sum()
        return gt / (len(a) * len(b))
    base = float(auc_of(p, q))
    vals = [auc_of(p[rng.integers(0, len(p), len(p))], q[rng.integers(0, len(q), len(q))]) for _ in range(n_boot)]
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return base, float(lo), float(hi)


def binary_confusion(y_true: Sequence[int], y_pred: Sequence[int]) -> Dict[str, float]:
    """Lớp dương = 1 (ví dụ 'không đạt'). Trả TP/FP/FN/TN và sens/spec/PPV/NPV kèm Wilson CI."""
    t = np.asarray(y_true, dtype=int); p = np.asarray(y_pred, dtype=int)
    tp = int(((t == 1) & (p == 1)).sum()); fp = int(((t == 0) & (p == 1)).sum())
    fn = int(((t == 1) & (p == 0)).sum()); tn = int(((t == 0) & (p == 0)).sum())
    out: Dict[str, float] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": int(len(t))}
    for name, k, n in (("sensitivity", tp, tp + fn), ("specificity", tn, tn + fp),
                       ("ppv", tp, tp + fp), ("npv", tn, tn + fn), ("accuracy", tp + tn, len(t))):
        v, lo, hi = wilson_ci(k, n)
        out[name], out[f"{name}_lo"], out[f"{name}_hi"] = v, lo, hi
    out["kappa"] = cohen_kappa(t, p)
    return out


def roc_points(y_true: Sequence[int], score: Sequence[float]) -> np.ndarray:
    """score CAO = khả năng thuộc lớp dương. Trả mảng [thr, tpr, fpr] sắp theo ngưỡng giảm."""
    t = np.asarray(y_true, dtype=int); s = np.asarray(score, dtype=float)
    m = np.isfinite(s); t, s = t[m], s[m]
    P, N = (t == 1).sum(), (t == 0).sum()
    if P == 0 or N == 0:
        return np.empty((0, 3))
    rows = []
    for thr in np.unique(np.concatenate([s, [s.max() + 1, s.min() - 1]]))[::-1]:
        pred = s >= thr
        rows.append((thr, (pred & (t == 1)).sum() / P, (pred & (t == 0)).sum() / N))
    return np.array(rows)


def youden_threshold(y_true: Sequence[int], score: Sequence[float]) -> Dict[str, float]:
    r = roc_points(y_true, score)
    if len(r) == 0:
        return {"threshold": NAN, "tpr": NAN, "fpr": NAN, "j": NAN}
    j = r[:, 1] - r[:, 2]
    i = int(np.argmax(j))
    return {"threshold": float(r[i, 0]), "tpr": float(r[i, 1]), "fpr": float(r[i, 2]), "j": float(j[i])}


def cohen_kappa(a: Sequence, b: Sequence, weights: Optional[str] = None) -> float:
    """Cohen's kappa (nhãn rời rạc). weights=None | 'linear' | 'quadratic' cho nhãn có thứ tự."""
    x, y = np.asarray(a), np.asarray(b)
    if len(x) == 0:
        return NAN
    cats = sorted(set(x.tolist()) | set(y.tolist()))
    k = len(cats)
    idx = {c: i for i, c in enumerate(cats)}
    O = np.zeros((k, k))
    for u, v in zip(x, y):
        O[idx[u], idx[v]] += 1
    n = O.sum()
    E = np.outer(O.sum(1), O.sum(0)) / n
    if weights is None:
        W = 1 - np.eye(k)
    else:
        d = np.abs(np.subtract.outer(np.arange(k), np.arange(k))).astype(float)
        W = d / max(k - 1, 1) if weights == "linear" else (d / max(k - 1, 1)) ** 2
    den = (W * E).sum()
    return float(1 - (W * O).sum() / den) if den > 1e-12 else NAN


def permutation_paired_p(a: Sequence[float], b: Sequence[float], n_perm: int = 10000, seed: int = 0) -> float:
    """Kiểm định hoán vị ghép cặp 2 phía cho trung bình hiệu (a-b)."""
    x, y = finite_pair(a, b)
    if len(x) < 3:
        return NAN
    d = x - y
    rng = np.random.default_rng(seed)
    obs = abs(d.mean())
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(d)))
    perm = np.abs((signs * d).mean(axis=1))
    return float((np.sum(perm >= obs - 1e-12) + 1) / (n_perm + 1))


def rank_agreement(base: Sequence[float], other: Sequence[float]) -> Dict[str, float]:
    """So sánh 2 bộ điểm trên CÙNG các clip: Spearman, |Δ| trung bình/p90/max, số clip đổi mức xếp loại."""
    a, b = finite_pair(base, other)
    if len(a) < 3:
        return {"n": int(len(a)), "spearman": NAN, "mean_abs_delta": NAN, "p90_abs_delta": NAN,
                "max_abs_delta": NAN, "mean_delta": NAN}
    d = b - a
    rho, _ = spearman(a, b)
    return {"n": int(len(a)), "spearman": rho, "mean_abs_delta": float(np.abs(d).mean()),
            "p90_abs_delta": float(np.percentile(np.abs(d), 90)), "max_abs_delta": float(np.abs(d).max()),
            "mean_delta": float(d.mean())}


def grade_of(score: float, good: float = 85.0, warn: float = 60.0) -> str:
    if not np.isfinite(score):
        return "n/a"
    return "good" if score >= good else "warn" if score >= warn else "fail"


def grade_change_rate(base: Sequence[float], other: Sequence[float], good: float = 85.0, warn: float = 60.0
                      ) -> Tuple[int, int]:
    a, b = np.asarray(base, dtype=float), np.asarray(other, dtype=float)
    m = np.isfinite(a) & np.isfinite(b)
    ch = sum(grade_of(x, good, warn) != grade_of(y, good, warn) for x, y in zip(a[m], b[m]))
    return int(ch), int(m.sum())
