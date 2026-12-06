# orchestrator/domain/utils/calculate_metrics.py
from __future__ import annotations

from math import ceil, sqrt
from typing import Dict, List, Optional, Tuple

_Z_95 = 1.96


def _proportion(k: int, n: int) -> Tuple[Optional[float], Optional[List[float]]]:
    """k out of n as (value, [low, high]) with a 95% Wilson score interval.

    n == 0 means the metric is undefined (no cases it could be computed on):
    returns (None, None) instead of 0.0, since 0.0 would read as "bad".
    """
    if n == 0:
        return None, None
    p = k / n
    z2 = _Z_95**2
    denom = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    half = _Z_95 * sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return p, [max(0.0, center - half), min(1.0, center + half)]


def metrics_from_counts(tp: int, fp: int, fn: int, tn: int) -> dict:
    """The four counts plus every metric derived from them, each metric with
    its 95% Wilson interval as `<metric>_ci`. A metric whose denominator is 0
    is None, and so is its interval.

    Counting is on answer level (see compute_metrics_from_rows): a wrong value
    is one FP and one FN, so the four counts are not a partition of the
    (document, label) pairs.
    """
    out = {"tp": tp, "fp": fp, "fn": fn, "tn": tn}
    for name, k, n in (
        ("precision", tp, tp + fp),
        ("recall", tp, tp + fn),
        ("specificity", tn, tn + fp),
        ("npv", tn, tn + fn),
    ):
        value, ci = _proportion(k, n)
        out[name] = value
        out[f"{name}_ci"] = ci
    return out


def _avg(xs: List[float]) -> Optional[float]:
    return sum(xs) / len(xs) if xs else None


def _p95(xs: List[float]) -> Optional[float]:
    if not xs:
        return None
    s = sorted(xs)
    # nearest rank: the smallest value with at least 95 % of the values at or below it
    i = ceil(0.95 * len(s)) - 1
    return float(s[i])


def compute_metrics_from_rows(
    gt_rows: List[dict],
    pred_rows: List[dict],
    labels: List[str],
) -> dict:
    """
     Strict literal equality evaluation.

    Expects gt rows shaped like:
       {"html_hash": "...", "filename": "...", "labels": {"Patient": "John", "TNM": "T2", ...}}

    and pred rows shaped like:
      {"html_hash": "...", "filename": "...", "labels": {"Patient": "John", "TNM": "T2", ...},
       "dom_match_by_label": {"Patient": True, "TNM": None, ...},
       "task_ms_total": 1200.0, "task_ms_llm_total": 900.0,
       "task_ms_dom_extract": 200.0, "task_ms_dom_match": 100.0}


    Rows of gt_rows and pred_rows are matched by `html_hash` (the content of the
    document), not by filename. Both lists must contain exactly the same html_hash
    values, each at most once per list, otherwise ValueError. `filename` is only
    used for display and is taken from the gt row.

    `labels` is the label set of the project (single source of truth). Every
     label in it is evaluated for every file, even if it occurs in no row. A row
     containing a label that is not in `labels` raises ValueError.

    For each (html_hash, label):
       - TP if both present and identical
       - FP+FN if both present but different (wrong extraction counts as both)
       - FN if GT present, pred is the literal <<<NO_MATCH>>> sentinel
       - FP+FN if GT present, pred is empty or missing (not the sentinel): a broken answer
         counts as a wrong answer (FP) and the correct value is missed (FN)
       - FP if pred present, GT missing
       - TN if GT missing and pred is the literal <<<NO_MATCH>>> sentinel
       - FP if GT missing and pred is falsy but NOT the sentinel (empty
         string [seems currently impossible for an LLM to actively provide a blank answer],
         None [seems currently impossible for an LLM to actively provide a blank answer without error],
         missing key) — the model failed to signal no-match
         via the required sentinel convention, which is itself a real,
         countable error

    The counts are on answer level: a wrong value is both a wrong answer (FP) and
    a missed correct value (FN). The metrics are computed from the counts in
    metrics_from_counts (precision, recall, specificity, NPV, each with a 95%
    Wilson interval). The intervals assume independent (document, label) pairs,
    which does not hold perfectly for micro (labels of one document can be
    correlated); this is tolerated.

     Returns:
       {
         "micro": metrics_from_counts(...),   # counts + metrics + <metric>_ci
         "per_label": {label: metrics_from_counts(...)},
         "labels": all_labels,
         "filenames_count": len(all_hashes),
         "performance": {...},   # averages of the four task times, p95 of total and LLM time
       }
    """
    gt_by_hash = {r["html_hash"]: r for r in gt_rows}
    pred_by_hash = {r["html_hash"]: r for r in pred_rows}
    if len(gt_by_hash) != len(gt_rows) or len(pred_by_hash) != len(pred_rows):
        raise ValueError("an html_hash occurs more than once in gt_rows or in pred_rows")

    if gt_by_hash.keys() != pred_by_hash.keys():
        raise ValueError(
            "gt_rows and pred_rows must contain the same html_hash values: "
            f"only in gt: {sorted(gt_by_hash.keys() - pred_by_hash.keys())}, "
            f"only in pred: {sorted(pred_by_hash.keys() - gt_by_hash.keys())}"
        )
    all_hashes = sorted(gt_by_hash, key=lambda h: gt_by_hash[h]["filename"])
    all_labels = sorted(labels)

    labels_in_rows = set()
    for r in gt_rows + pred_rows:
        labels_in_rows |= set((r.get("labels") or {}).keys())
    unknown_labels = sorted(labels_in_rows - set(all_labels))
    if unknown_labels:
        raise ValueError(f"rows contain labels not defined for the project: {unknown_labels}")

    per_label: Dict[str, dict] = {}
    task_metrics_by_hash: Dict[str, dict] = {}

    TP = FP = FN = TN = 0
    perf_task_ms_total: List[float] = []
    perf_task_ms_llm_total: List[float] = []
    perf_task_ms_dom_extract: List[float] = []
    perf_task_ms_dom_match: List[float] = []

    for lab in all_labels:
        tp = fp = fn = tn = 0
        for html_hash in all_hashes:
            if html_hash not in task_metrics_by_hash:
                task_metrics_by_hash[html_hash] = {
                    "filename": gt_by_hash[html_hash]["filename"],
                    "per_label": {},
                    "counts": {"tp": 0, "fp": 0, "fn": 0, "tn": 0},
                }

            # collect perf once per task (not per label)
            if not task_metrics_by_hash[html_hash].get("_perf_collected"):
                pred = pred_by_hash[html_hash]
                perf_task_ms_total.append(float(pred["task_ms_total"]))
                perf_task_ms_llm_total.append(float(pred["task_ms_llm_total"]))
                perf_task_ms_dom_extract.append(float(pred["task_ms_dom_extract"]))
                perf_task_ms_dom_match.append(float(pred["task_ms_dom_match"]))
                task_metrics_by_hash[html_hash]["_perf_collected"] = True

            gt_val = (gt_by_hash[html_hash].get("labels") or {}).get(lab, "")
            pr_val = (pred_by_hash[html_hash].get("labels") or {}).get(lab, "")

            gt_present = bool(gt_val)
            pr_no_match = pr_val == "<<<NO_MATCH>>>"
            pr_present = bool(pr_val) and not pr_no_match

            if gt_present and pr_present:
                if gt_val == pr_val:
                    tp += 1
                    status = "tp"
                    task_metrics_by_hash[html_hash]["counts"]["tp"] += 1
                else:
                    fp += 1
                    fn += 1
                    status = "fp_fn"
                    task_metrics_by_hash[html_hash]["counts"]["fp"] += 1
                    task_metrics_by_hash[html_hash]["counts"]["fn"] += 1

            elif gt_present and pr_no_match:
                fn += 1
                status = "fn"
                task_metrics_by_hash[html_hash]["counts"]["fn"] += 1

            elif gt_present:
                # pred is empty or missing, but not the NO_MATCH sentinel: like a wrong value
                fp += 1
                fn += 1
                status = "fp_fn"
                task_metrics_by_hash[html_hash]["counts"]["fp"] += 1
                task_metrics_by_hash[html_hash]["counts"]["fn"] += 1

            elif (not gt_present) and pr_present:
                fp += 1
                status = "fp"
                task_metrics_by_hash[html_hash]["counts"]["fp"] += 1

            elif (not gt_present) and pr_no_match:
                tn += 1
                status = "tn"
                task_metrics_by_hash[html_hash]["counts"]["tn"] += 1

            else:
                # not gt_present, and pr_val is falsy but NOT the literal
                # <<<NO_MATCH>>> sentinel (empty string, None, missing key).
                # this would require an LLM to provide
                # an empty answer or return something falsy without producing an error
                # so it is a secuirty measure for something that seems impossible
                fp += 1
                status = "fp"
                task_metrics_by_hash[html_hash]["counts"]["fp"] += 1

            task_metrics_by_hash[html_hash]["per_label"][lab] = {
                "gt": gt_val,
                "pred": pr_val,
                "dom_match": (pred_by_hash[html_hash].get("dom_match_by_label") or {}).get(lab),
                "status": status,
            }

        TP += tp
        FP += fp
        FN += fn
        TN += tn

        per_label[lab] = metrics_from_counts(tp, fp, fn, tn)

    performance = {
        "task_ms_total_avg": _avg(perf_task_ms_total),
        "task_ms_total_p95": _p95(perf_task_ms_total),
        "task_ms_llm_total_avg": _avg(perf_task_ms_llm_total),
        "task_ms_llm_total_p95": _p95(perf_task_ms_llm_total),
        "task_ms_dom_extract_avg": _avg(perf_task_ms_dom_extract),
        "task_ms_dom_match_avg": _avg(perf_task_ms_dom_match),
    }

    # remove internal guard flags from output
    for t in task_metrics_by_hash.values():
        t.pop("_perf_collected", None)

    return {
        "micro": metrics_from_counts(TP, FP, FN, TN),
        "per_label": per_label,
        "labels": all_labels,
        "filenames_count": len(all_hashes),
        "task_metrics": [task_metrics_by_hash[h] for h in all_hashes],
        "performance": performance,
    }
