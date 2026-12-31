// src/api/FHIRUploadAndConversionPage/api.js
import { request } from "../shared/request.js";
const ORCH_BASE = import.meta.env.VITE_ORCH_BASE || "http://localhost:5001";
const r = (path, opts) => request(ORCH_BASE, path, opts);
const post = (path, body) =>
  r(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const getFhirQueries = () => r(`/fhir/queries`);
export const startFhirImport = (payload) => post(`/fhir/import`, payload);
export const getFhirImportStatus = (jobId) => r(`/fhir/status/${encodeURIComponent(jobId)}`);
export const cancelFhirImport = (jobId) => post(`/fhir/cancel`, { job_id: jobId });
export const discardFhirImport = (jobId) => post(`/fhir/discard`, { job_id: jobId });
