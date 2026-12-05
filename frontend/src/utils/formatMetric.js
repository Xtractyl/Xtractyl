// src/utils/formatMetric.js

export const METRICS = [
  { key: "precision", label: "Precision" },
  { key: "recall", label: "Recall" },
  { key: "specificity", label: "Specificity" },
  { key: "npv", label: "NPV" },
];

export function formatValue(m, key) {
  const value = m[key];
  return value === null ? "—" : value.toFixed(3);
}

export function formatCi(m, key) {
  const ci = m[`${key}_ci`];
  return ci === null ? "—" : `[${ci[0].toFixed(3)}, ${ci[1].toFixed(3)}]`;
}

export function formatMetric(m, key) {
  return m[key] === null ? "—" : `${formatValue(m, key)} ${formatCi(m, key)}`;
}

export function formatMs(value) {
  return value === null ? "—" : value.toFixed(1);
}
