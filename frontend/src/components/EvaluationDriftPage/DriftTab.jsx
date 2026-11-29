// frontend/src/components/EvaluationDriftPage/DriftTab.jsx
import { useEffect, useState } from "react";
import { fetchDriftView } from "../../api/EvaluationDriftPage/api.js";
import { METRICS, formatMetric } from "../../utils/formatMetric.js";

export default function DriftTab({ projectName, scope }) {
  const [entries, setEntries] = useState([]);
  const [expanded, setExpanded] = useState(null);

  useEffect(() => {
    if (!projectName) {
      setEntries([]);
      return;
    }
    fetchDriftView(projectName, scope).then((data) => setEntries(data.entries || []));
  }, [projectName, scope]);

  if (!projectName)
    return <p className="text-sm text-xtractyl-outline/70">Please select a project.</p>;

  if (entries.length < 2)
    return (
      <p className="text-sm text-xtractyl-outline/70">
        No drift chain yet (at least 2 non-overlapping document sets with the identical
        configuration) for this project, in the selected scope.
      </p>
    );

  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="text-left text-xtractyl-outline/70">
          <th className="pr-4">Ground Truth Set</th>
          <th className="pr-4">Comparison Project</th>
          <th className="pr-4">Model</th>
          {METRICS.map(({ key, label }) => (
            <th key={key} className="pr-4">
              {label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {entries.map((e, i) => {
          const { micro, per_label: perLabel } = e.metrics;
          const labelNames = Object.keys(perLabel);
          const isExpanded = expanded === i;
          return (
            <>
              <tr
                key={i}
                className="cursor-pointer hover:bg-xtractyl-offwhite"
                onClick={() => setExpanded(isExpanded ? null : i)}
              >
                <td className="pr-4">{e.groundtruth_project}</td>
                <td className="pr-4">{e.comparison_project || "—"}</td>
                <td className="pr-4">{e.model || "—"}</td>
                {METRICS.map(({ key }) => (
                  <td key={key} className="pr-4">
                    {formatMetric(micro, key)}
                  </td>
                ))}
              </tr>
              {isExpanded && labelNames.length > 0 && (
                <tr key={`${i}-detail`}>
                  <td colSpan={7} className="bg-xtractyl-offwhite/50 px-4 py-2">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="text-left text-xtractyl-outline/70">
                          <th className="pr-4">Label</th>
                          {METRICS.map(({ key, label }) => (
                            <th key={key} className="pr-4">
                              {label}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {labelNames.map((label) => (
                          <tr key={label}>
                            <td className="pr-4">{label}</td>
                            {METRICS.map(({ key }) => (
                              <td key={key} className="pr-4">
                                {formatMetric(perLabel[label], key)}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </td>
                </tr>
              )}
            </>
          );
        })}
      </tbody>
    </table>
  );
}
