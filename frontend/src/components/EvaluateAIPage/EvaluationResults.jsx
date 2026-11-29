// src/components/EvaluateAIPage/EvaluationResults.jsx
import React from "react";
import { METRICS, formatCi, formatValue } from "../../utils/formatMetric.js";

export default function EvaluationResults({ loading, errorMsg, result }) {
  if (loading) return <div className="mt-6">Running evaluation…</div>;
  if (errorMsg) return <div className="mt-6 text-xtractyl-orange">{errorMsg}</div>;
  if (!result) return null;

  const payload = result?.data ?? result?.logs ?? result;
  const metrics = payload.metrics || {};
  const micro = metrics.micro || {};
  const perLabel = metrics.per_label || {};
  const taskMetrics = metrics.task_metrics || [];

  function Metric({ label, value }) {
    return (
      <div className="p-3 bg-xtractyl-white rounded border border-xtractyl-outline/20">
        <div className="text-xs text-xtractyl-outline/80">{label}</div>
        <div className="text-lg font-semibold text-xtractyl-darktext">
          {typeof value === "number" ? value.toFixed(3) : "—"}
        </div>
      </div>
    );
  }

  function RateMetric({ label, m, metricKey }) {
    return (
      <div className="p-3 bg-xtractyl-white rounded border border-xtractyl-outline/20">
        <div className="text-xs text-xtractyl-outline/80">{label}</div>
        <div className="text-lg font-semibold text-xtractyl-darktext">
          {formatValue(m, metricKey)}
        </div>
        <div className="text-xs text-xtractyl-outline/80">95% CI {formatCi(m, metricKey)}</div>
      </div>
    );
  }

  return (
    <div className="mt-8 space-y-6">
      {/* ---------- Project Info ---------- */}
      <div>
        <h2 className="text-xl font-semibold text-xtractyl-outline border-b pb-1">
          Project Information
        </h2>

        <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div className="p-3 bg-xtractyl-white rounded border">
            <div className="font-semibold">Groundtruth Project</div>
            <div className="mt-1">
              Name: <b>{payload.groundtruth_project}</b>
              <br />
              ID: {payload.groundtruth_project_id}
            </div>
          </div>

          <div className="p-3 bg-xtractyl-white rounded border">
            <div className="font-semibold">Comparison Project</div>
            <div className="mt-1">
              Name: <b>{payload.comparison_project}</b>
              <br />
              ID: {payload.comparison_project_id}
              <br />
              Run time: {payload.run_at_raw ? new Date(payload.run_at_raw).toLocaleString() : "—"}
            </div>
          </div>
        </div>
      </div>

      {/* ---------- Overall Metrics ---------- */}
      <div>
        <h2 className="text-xl font-semibold border-b pb-1">Overall Metrics (Micro)</h2>

        <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          {metrics.micro &&
            METRICS.map(({ key, label }) => (
              <RateMetric key={key} label={label} m={micro} metricKey={key} />
            ))}
        </div>

        <div className="mt-2 text-xs">
          TP {micro.tp} · FP {micro.fp} · FN {micro.fn} · TN {micro.tn}
        </div>
      </div>

      {/* ---------- Per-Label Metrics ---------- */}
      <div>
        <h2 className="text-xl font-semibold border-b pb-1">Per-Label Metrics</h2>

        <div className="mt-4 space-y-4">
          {Object.entries(perLabel).map(([label, m]) => (
            <div key={label} className="p-3 bg-xtractyl-white rounded border">
              <div className="font-semibold text-sm mb-2">{label}</div>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                {METRICS.map(({ key, label: metricLabel }) => (
                  <RateMetric key={key} label={metricLabel} m={m} metricKey={key} />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ---------- Per-Task Details ---------- */}
      <div>
        <h2 className="text-xl font-semibold border-b pb-1">Per-Task Details</h2>

        <div className="mt-4 space-y-4">
          {taskMetrics.map((t) => {
            return (
              <div key={t.filename} className="p-3 bg-xtractyl-white rounded border">
                <div className="font-semibold text-sm mb-2">{t.filename}</div>

                <table className="min-w-full border text-xs mb-3">
                  <thead className="bg-xtractyl-white">
                    <tr>
                      <th className="border px-2 py-1">Label</th>
                      <th className="border px-2 py-1">GT</th>
                      <th className="border px-2 py-1">Pred</th>
                      <th className="border px-2 py-1">DOM</th>
                      <th className="border px-2 py-1">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(t.per_label || {}).map(([lab, v]) => (
                      <tr key={lab}>
                        <td className="border px-2 py-1">{lab}</td>
                        <td className="border px-2 py-1">{v.gt ?? "—"}</td>
                        <td className="border px-2 py-1">{v.pred ?? "—"}</td>
                        <td className="border px-2 py-1 text-xtractyl-outline/70">
                          {v.dom_match === true ? "ok" : v.dom_match === false ? "x" : "—"}
                        </td>
                        <td className="border px-2 py-1">{v.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          })}
        </div>
      </div>

      {/* ---------- Performance Metrics (Aggregated) ---------- */}
      {metrics.performance && (
        <div>
          <h2 className="text-xl font-semibold text-xtractyl-outline border-b border-xtractyl-outline/20 pb-1">
            Performance (Backend)
          </h2>

          <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <Metric
              label="Average Time Per Task [DOM extraction + LLM + DOM matching] (ms)"
              value={metrics.performance.task_ms_total_avg}
            />
            <Metric
              label="Average DOM Extraction Time Per Task (ms)"
              value={metrics.performance.task_ms_dom_extract_avg}
            />
            <Metric
              label="Average DOM Matching Time Per Task (ms)"
              value={metrics.performance.task_ms_dom_match_avg}
            />
            <Metric
              label="Average LLM Time Per Task (ms)"
              value={metrics.performance.task_ms_llm_total_avg}
            />
          </div>

          <div className="mt-3 text-xs text-xtractyl-outline/80">
            Number of Tasks: {metrics.performance.n_tasks_with_perf} · p95 for Time Per Task [DOM
            extraction + LLM + DOM matching]: {metrics.performance.task_ms_total_p95.toFixed(1)} ms
            · p95 for LLM Time Per Task: {metrics.performance.task_ms_llm_total_p95.toFixed(1)} ms
          </div>
        </div>
      )}
    </div>
  );
}
