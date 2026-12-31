import { useState, useEffect } from "react";
import {
  startFhirImport,
  getFhirImportStatus,
  cancelFhirImport,
  discardFhirImport,
} from "../../api/FHIRUploadAndConversionPage/api.js";

const STORAGE_KEY = "fhirImportJobId";

export default function useFhirImportJob(projectName) {
  const [jobId, setJobId] = useState(() => localStorage.getItem(STORAGE_KEY));
  const [jobStatus, setJobStatus] = useState(null);
  const [serverMsg, setServerMsg] = useState("");
  const [submitBusy, setSubmitBusy] = useState(false);

  const persistJobId = (id) => {
    setJobId(id);
    if (id) localStorage.setItem(STORAGE_KEY, id);
    else localStorage.removeItem(STORAGE_KEY);
  };

  const handleSubmit = async ({ queryKey, dateFrom, dateTo, minSampleSize, maxSampleSize }) => {
    setServerMsg("");
    setJobStatus(null);
    setSubmitBusy(true);
    try {
      const res = await startFhirImport({
        project: projectName,
        query_key: queryKey,
        date_from: dateFrom,
        date_to: dateTo,
        min_sample_size: Number(minSampleSize),
        max_sample_size: Number(maxSampleSize),
      });
      persistJobId(res.job_id);
    } catch (err) {
      setServerMsg(err.message || "Couldn't start import.");
    } finally {
      setSubmitBusy(false);
    }
  };

  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    let timer = null;

    const tick = async () => {
      try {
        const s = await getFhirImportStatus(jobId);
        if (cancelled) return;
        setJobStatus(s);
        if (["done", "failed", "cancelled"].includes(s.status)) {
          persistJobId(null);
          setServerMsg(
            s.status === "done"
              ? "Import complete."
              : s.status === "failed"
                ? `Import failed.${s.error ? ` ${s.error}` : ""}`
                : "Import cancelled."
          );
          if (s.status !== "done") discardFhirImport(jobId).catch(() => {});
          return;
        }
      } catch (err) {
        if (cancelled) return;
        if (err.status === 404) {
          persistJobId(null);
          setJobStatus(null);
          return;
        }
      }
      timer = setTimeout(tick, 1500);
    };

    tick();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobId]);

  const handleCancel = async () => {
    if (!jobId) return;
    try {
      await cancelFhirImport(jobId);
      setServerMsg("Cancelling…");
    } catch (err) {
      setServerMsg(err.message || "Couldn't cancel import.");
    }
  };

  return { jobId, jobStatus, serverMsg, submitBusy, handleSubmit, handleCancel };
}
