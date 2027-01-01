# FHIR import

## Flow
1. The frontend lists the predefined queries.
2. The user picks a query and enters project name, date range,
   max and min sample size (POST /fhir/import).
3. The orchestrator creates the project and queues the job.
4. The worker searches the FHIR server, draws a sample and reports the plan.
5. The orchestrator decides whether the plan is feasible.
6. The worker loads each selected document and stores its JSON and HTML.

## Queries
Defined in orchestrator/config/fhir_queries.json and loaded at app start.
After a change run `docker compose up --build`.

- key, name, description: identify and explain the query
- resource_type: FHIR resource to search
- date_field: field the user's date range applies to
- search_params: fixed filters, the user cannot change them

## Decisions
- Both dates are included in the range.
- `timestamp` is Bundle.timestamp: when the bundle was created,
  not when the patient was treated.
- The sample uses a fixed seed: same candidates, same sample.
- One failing document fails the whole import.
- Failed FHIR requests are not retried, restart the import.

## Limits
- Only source `fhir_html` is supported.
- The worker can only process document Bundles, although
  resource_type is not restricted.
- `_include` must not be used in search_params.