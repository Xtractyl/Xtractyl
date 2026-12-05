# orchestrator/tests/unit/test_calculate_metrics.py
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
