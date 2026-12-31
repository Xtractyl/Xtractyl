// src/components/FHIRUploadAndConversionPage/FHIRUploadAndConversionCard.jsx
import { useState } from "react";
import useFhirQueries from "../../hooks/FHIRUploadAndConversionPage/useFhirQueries.js";
import useFhirImportJob from "../../hooks/FHIRUploadAndConversionPage/useFhirImportJob.js";
import { useAppContext } from "../../context/AppContext.jsx";

export default function FHIRUploadAndConversionCard() {
  const { projectName, saveProjectName } = useAppContext();
  const { queries, queriesError } = useFhirQueries();
  const { jobId, jobStatus, serverMsg, submitBusy, handleSubmit, handleCancel } =
    useFhirImportJob(projectName);

  const [form, setForm] = useState({
    queryKey: "",
    dateFrom: "",
    dateTo: "",
    minSampleSize: 1,
    maxSampleSize: 50,
  });
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  const queryKey = form.queryKey || queries[0]?.key || "";
  const query = queries.find((q) => q.key === queryKey);
  const busy = submitBusy || !!jobId;

  const field = (id, label, props) => (
    <div>
      <label htmlFor={id} className="block font-medium mb-1">
        {label}
      </label>
      <input id={id} required className="w-full p-2 border rounded" {...props} />
    </div>
  );

  return (
    <div className="p-6 bg-xtractyl-background min-h-screen text-xtractyl-darktext">
      <h1 className="text-2xl font-semibold mb-4">Import from FHIR</h1>
      <p className="text-xtractyl-outline/70 mb-6">
        Enter a project name and choose which documents to import.
      </p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSubmit({ ...form, queryKey });
        }}
        className="space-y-6"
      >
        {field("project-name", "Project name", {
          type: "text",
          value: projectName,
          onChange: (e) => saveProjectName(e.target.value.trim()),
          pattern: "[A-Za-z0-9_]{3,}",
          title: "At least 3 letters, numbers or underscores",
          placeholder: "e.g. 2026_oncology",
        })}

        <div>
          <label htmlFor="fhir-query" className="block font-medium mb-1">
            Query
          </label>
          <select
            id="fhir-query"
            required
            value={queryKey}
            onChange={set("queryKey")}
            className="w-full p-2 border rounded"
          >
            {queries.map((q) => (
              <option key={q.key} value={q.key}>
                {q.name}
              </option>
            ))}
          </select>
          {query && <p className="mt-2 text-sm text-xtractyl-outline">{query.description}</p>}
          {queriesError && <p className="mt-2 text-sm">{queriesError}</p>}
        </div>

        {field("date-from", "From", {
          type: "date",
          value: form.dateFrom,
          onChange: set("dateFrom"),
        })}
        {field("date-to", "To (inclusive)", {
          type: "date",
          value: form.dateTo,
          min: form.dateFrom,
          onChange: set("dateTo"),
        })}
        {field("min-sample", "Minimum number of documents", {
          type: "number",
          min: 1,
          value: form.minSampleSize,
          onChange: set("minSampleSize"),
        })}
        {field("max-sample", "Maximum number of documents", {
          type: "number",
          min: form.minSampleSize,
          value: form.maxSampleSize,
          onChange: set("maxSampleSize"),
        })}

        <button
          type="submit"
          disabled={busy}
          className={`bg-xtractyl-green text-xtractyl-white px-4 py-2 rounded hover:bg-xtractyl-green/80 transition ${
            busy ? "opacity-60 cursor-not-allowed" : ""
          }`}
        >
          {submitBusy ? "Submitting…" : jobId ? "Job running…" : "Start import"}
        </button>

        {serverMsg && <p className="text-sm mt-2">{serverMsg}</p>}
      </form>

      {jobId && (
        <div className="mt-6 bg-xtractyl-offwhite p-4 rounded">
          <div className="font-semibold">Active import job</div>
          <div className="text-sm">Job ID: {jobId}</div>
          {jobStatus && (
            <div className="text-sm">
              Status: {jobStatus.status}
              {jobStatus.total_files > 0 &&
                ` — ${jobStatus.imported_files}/${jobStatus.total_files} documents`}
            </div>
          )}
          {["planning", "importing"].includes(jobStatus?.status) && (
            <button
              type="button"
              onClick={handleCancel}
              className="mt-3 bg-xtractyl-outline text-xtractyl-white px-4 py-2 rounded hover:bg-xtractyl-outline/80 transition"
            >
              Cancel and Delete Project
            </button>
          )}
        </div>
      )}
    </div>
  );
}
