// frontend/src/components/EvaluateAIPage/EvaluationResults.test.jsx
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import EvaluationResults from "./EvaluationResults.jsx";

const result = {
  groundtruth_project: "gt-project",
  groundtruth_project_id: 11,
  comparison_project: "cmp-project",
  comparison_project_id: 22,
  run_at_raw: "2026-01-02T03:04:05Z",
  metrics: {
    micro: {
      tp: 1,
      fp: 2,
      fn: 3,
      tn: 4,
      precision: 0.5,
      precision_ci: [0.1, 0.9],
      recall: 0.25,
      recall_ci: [0.05, 0.7],
      specificity: 0.6,
      specificity_ci: [0.3, 0.85],
      npv: null,
      npv_ci: null,
    },
    per_label: {
      name: {
        precision: 0.9,
        precision_ci: [0.8, 0.95],
        recall: 0.8,
        recall_ci: [0.6, 0.9],
        specificity: 0.7,
        specificity_ci: [0.5, 0.8],
        npv: 0.4,
        npv_ci: [0.2, 0.6],
      },
    },
    filenames_count: 1,
    task_metrics: [
      {
        filename: "a.html",
        per_label: {
          name: { gt: "gt-value", pred: "pred-value", dom_match: true, status: "mismatch" },
        },
      },
    ],
    performance: {
      task_ms_total_avg: 101,
      task_ms_dom_extract_avg: 102,
      task_ms_dom_match_avg: 103,
      task_ms_llm_total_avg: 104,
      task_ms_total_p95: 200.55,
      task_ms_llm_total_p95: 150.25,
    },
  },
};

describe("EvaluationResults", () => {
  it("shows a loading hint while loading", () => {
    render(<EvaluationResults loading={true} errorMsg="" result={null} />);

    expect(screen.getByText("Running evaluation…")).toBeInTheDocument();
  });

  it("shows the error message", () => {
    render(<EvaluationResults loading={false} errorMsg="it failed" result={null} />);

    expect(screen.getByText("it failed")).toBeInTheDocument();
  });

  it("renders nothing without a result", () => {
    const { container } = render(<EvaluationResults loading={false} errorMsg="" result={null} />);

    expect(container).toBeEmptyDOMElement();
  });

  it("shows the project information", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.getByText("gt-project")).toBeInTheDocument();
    expect(screen.getByText("cmp-project")).toBeInTheDocument();
    expect(screen.getByText(/ID: 11/)).toBeInTheDocument();
    expect(screen.getByText(/ID: 22/)).toBeInTheDocument();
  });

  it("shows the micro metrics with three decimals, their intervals and the counts", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.getByText("0.500")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.100, 0.900]")).toBeInTheDocument();
    expect(screen.getByText("0.250")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.050, 0.700]")).toBeInTheDocument();
    expect(screen.getByText("0.600")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.300, 0.850]")).toBeInTheDocument();
    expect(screen.getByText(/TP 1 · FP 2 · FN 3 · TN 4/)).toBeInTheDocument();
  });

  it("shows an undefined metric (null) as a dash, also for its interval", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.getByText("—")).toBeInTheDocument();
    expect(screen.getByText("95% CI —")).toBeInTheDocument();
  });

  it("shows the per-label metrics with their intervals", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.getByText("0.900")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.800, 0.950]")).toBeInTheDocument();
    expect(screen.getByText("0.800")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.600, 0.900]")).toBeInTheDocument();
    expect(screen.getByText("0.700")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.500, 0.800]")).toBeInTheDocument();
    expect(screen.getByText("0.400")).toBeInTheDocument();
    expect(screen.getByText("95% CI [0.200, 0.600]")).toBeInTheDocument();
  });

  it("does not show F1 or Accuracy any more", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.queryByText("F1")).not.toBeInTheDocument();
    expect(screen.queryByText("Accuracy")).not.toBeInTheDocument();
  });

  it("shows the per-task details with GT, prediction, DOM match and status", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.getByText("a.html")).toBeInTheDocument();
    expect(screen.getByText("gt-value")).toBeInTheDocument();
    expect(screen.getByText("pred-value")).toBeInTheDocument();
    expect(screen.getByText("mismatch")).toBeInTheDocument();
  });

  it("shows the aggregated backend performance when present", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={result} />);

    expect(screen.getByText("Performance (Backend)")).toBeInTheDocument();
    expect(screen.getByText("101.000")).toBeInTheDocument();
    expect(screen.getByText(/Number of Tasks: 1/)).toBeInTheDocument();
    expect(screen.getByText(/200\.6 ms/)).toBeInTheDocument();
    expect(screen.getByText(/150\.3 ms/)).toBeInTheDocument();
  });

  it("shows averages and p95 as dashes when no task has performance data", () => {
    const noTasks = {
      ...result,
      metrics: {
        ...result.metrics,
        filenames_count: 0,
        task_metrics: [],
        performance: {
          task_ms_total_avg: null,
          task_ms_dom_extract_avg: null,
          task_ms_dom_match_avg: null,
          task_ms_llm_total_avg: null,
          task_ms_total_p95: null,
          task_ms_llm_total_p95: null,
        },
      },
    };

    render(<EvaluationResults loading={false} errorMsg="" result={noTasks} />);

    expect(screen.getByText(/Number of Tasks: 0/)).toBeInTheDocument();
    expect(screen.getByText(/: — ms · p95 for LLM Time Per Task: — ms/)).toBeInTheDocument();
  });

  it("hides the backend performance section when there is none", () => {
    const withoutPerformance = {
      ...result,
      metrics: { ...result.metrics, performance: undefined },
    };

    render(<EvaluationResults loading={false} errorMsg="" result={withoutPerformance} />);

    expect(screen.queryByText("Performance (Backend)")).not.toBeInTheDocument();
  });

  it("accepts the payload wrapped in data", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={{ data: result }} />);

    expect(screen.getByText("gt-project")).toBeInTheDocument();
  });

  it("accepts the payload wrapped in logs", () => {
    render(<EvaluationResults loading={false} errorMsg="" result={{ logs: result }} />);

    expect(screen.getByText("cmp-project")).toBeInTheDocument();
  });

  it("renders without metrics instead of crashing", () => {
    render(
      <EvaluationResults loading={false} errorMsg="" result={{ groundtruth_project: "gt-only" }} />
    );

    expect(screen.getByText("gt-only")).toBeInTheDocument();
    expect(screen.getByText("Overall Metrics (Micro)")).toBeInTheDocument();
  });
});
