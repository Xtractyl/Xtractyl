import { useState, useEffect } from "react";
import { getFhirQueries } from "../../api/FHIRUploadAndConversionPage/api.js";

export default function useFhirQueries() {
  const [queries, setQueries] = useState([]);
  const [queriesError, setQueriesError] = useState("");

  useEffect(() => {
    getFhirQueries()
      .then((data) => setQueries(data.queries.filter((q) => q.source === "fhir_html")))
      .catch((err) => setQueriesError(err.message || "Couldn't load FHIR queries."));
  }, []);

  return { queries, queriesError };
}
