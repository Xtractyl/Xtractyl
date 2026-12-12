# orchestrator/tests/unit/domain/utils/test_calculate_metrics.py
import json
import re
from pathlib import Path

import pytest
from domain.utils.calculate_metrics import _p95, compute_metrics_from_rows


def test_p95_of_empty_list_is_none():
    assert _p95([]) is None


def test_p95_of_single_value_is_that_value():
    assert _p95([7.0]) == 7.0


@pytest.mark.parametrize(
    "n, expected",
    [
        (2, 2.0),  # ceil(1.9) = 2 -> 2nd value
        (13, 13.0),  # ceil(12.35) = 13 -> the old rounding returned the 12th value
        (20, 19.0),  # ceil(19.0) = 19 -> exactly 95 % reached, not the maximum
        (21, 20.0),  # ceil(19.95) = 20
        (100, 95.0),  # ceil(95.0) = 95
    ],
)
def test_p95_is_the_smallest_value_with_at_least_95_percent_at_or_below(n, expected):
    xs = [float(v) for v in range(n, 0, -1)]  # unsorted on purpose: n, n-1, ..., 1

    assert _p95(xs) == expected


def test_p95_does_not_modify_the_input():
    xs = [3.0, 1.0, 2.0]

    _p95(xs)

    assert xs == [3.0, 1.0, 2.0]


def _rows_with_dom_match(dom_match_by_label):
    gt = [{"html_hash": "h1", "filename": "a.html", "labels": {"A": "x"}}]
    pred = [
        {
            "html_hash": "h1",
            "filename": "a.html",
            "labels": {"A": "x"},
            "dom_match_by_label": dom_match_by_label,
            "task_ms_total": 3.0,
            "task_ms_llm_total": 2.0,
            "task_ms_dom_extract": 0.5,
            "task_ms_dom_match": 0.5,
        }
    ]
    return gt, pred


@pytest.mark.parametrize("dom_match_by_label", [{}, None])
def test_missing_dom_match_for_a_label_is_none(dom_match_by_label):
    gt, pred = _rows_with_dom_match(dom_match_by_label)

    result = compute_metrics_from_rows(gt, pred, ["A"])

    assert result["task_metrics"][0]["per_label"]["A"]["dom_match"] is None


def test_dom_match_is_passed_through():
    gt, pred = _rows_with_dom_match({"A": True})

    result = compute_metrics_from_rows(gt, pred, ["A"])

    assert result["task_metrics"][0]["per_label"]["A"]["dom_match"] is True


NO_MATCH = "<<<NO_MATCH>>>"


def _single_pair(gt_labels, pred_labels):
    gt = [{"html_hash": "h1", "filename": "a.html", "labels": gt_labels}]
    pred = [
        {
            "html_hash": "h1",
            "filename": "a.html",
            "labels": pred_labels,
            "dom_match_by_label": {},
            "task_ms_total": 3.0,
            "task_ms_llm_total": 2.0,
            "task_ms_dom_extract": 0.5,
            "task_ms_dom_match": 0.5,
        }
    ]
    return gt, pred


@pytest.mark.parametrize(
    "gt_labels, pred_labels, expected",
    [
        ({"A": "x"}, {"A": "x"}, (1, 0, 0, 0)),  # value, same value: TP
        ({"A": "x"}, {"A": "y"}, (0, 1, 1, 0)),  # value, different value: FP and FN
        ({"A": "x"}, {"A": NO_MATCH}, (0, 0, 1, 0)),  # value, NO_MATCH: FN
        ({"A": "x"}, {"A": ""}, (0, 1, 1, 0)),  # value, empty: FP and FN
        ({"A": "x"}, {}, (0, 1, 1, 0)),  # value, missing: FP and FN
        ({}, {"A": "y"}, (0, 1, 0, 0)),  # none, value: FP
        ({}, {"A": NO_MATCH}, (0, 0, 0, 1)),  # none, NO_MATCH: TN
        ({}, {"A": ""}, (0, 1, 0, 0)),  # none, empty: FP
        ({}, {}, (0, 1, 0, 0)),  # none, missing: FP
    ],
)
def test_decision_table_counts(gt_labels, pred_labels, expected):
    gt, pred = _single_pair(gt_labels, pred_labels)

    micro = compute_metrics_from_rows(gt, pred, ["A"])["micro"]

    assert (micro["tp"], micro["fp"], micro["fn"], micro["tn"]) == expected


# ---------------------------------------------------------------------------
# Data-driven tests for compute_metrics_from_rows
#
# One folder per case. Positive cases hold gt_rows.json, pred_rows.json, labels.json and the
# complete expected output in expected.json. Negative cases hold the same inputs and an
# expected_error.json ({"match": "<part of the ValueError message>"}).
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).parent / "data" / "compute_metrics_from_rows"
ROUND_DIGITS = 6


def _cases(kind):
    folder = DATA_DIR / kind
    return sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _inputs(case_dir):
    return (
        _load(case_dir / "gt_rows.json"),
        _load(case_dir / "pred_rows.json"),
        _load(case_dir / "labels.json"),
    )


def _rounded(value):
    if isinstance(value, float):
        return round(value, ROUND_DIGITS)
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    return value


@pytest.mark.parametrize("case_dir", _cases("positive"), ids=lambda p: p.name)
def test_output_matches_expected(case_dir):
    gt_rows, pred_rows, labels = _inputs(case_dir)

    actual = compute_metrics_from_rows(gt_rows, pred_rows, labels)

    assert _rounded(actual) == _rounded(_load(case_dir / "expected.json"))


@pytest.mark.parametrize("case_dir", _cases("negative"), ids=lambda p: p.name)
def test_invalid_input_raises_value_error(case_dir):
    gt_rows, pred_rows, labels = _inputs(case_dir)
    message = _load(case_dir / "expected_error.json")["match"]

    with pytest.raises(ValueError, match=re.escape(message)):
        compute_metrics_from_rows(gt_rows, pred_rows, labels)


def test_template_matches_its_captured_output():
    """Snapshot, not proof of correctness: overall.json is the output of the code itself and
    only catches unintended changes of the output."""
    template = DATA_DIR / "template"
    gt_rows, pred_rows, labels = _inputs(template)

    actual = compute_metrics_from_rows(gt_rows, pred_rows, labels)

    assert _rounded(actual) == _rounded(_load(template / "overall.json"))
