<p align="center">
  <img src="assets/xtractyl_corporate_without_date_no_bg.png" alt="Xtractyl logo" width="160"/>
</p>


# Evaluate (and soon host) models for LLM-based literal data extraction

![Lint](https://github.com/Xtractyl/xtractyl/actions/workflows/lint.yml/badge.svg)
![Unit Tests](https://github.com/Xtractyl/xtractyl/actions/workflows/unit.yml/badge.svg)
![Smoke Tests](https://github.com/Xtractyl/xtractyl/actions/workflows/smoke.yml/badge.svg)
![License](https://img.shields.io/badge/license-non--commercial-red)
![Status](https://img.shields.io/badge/status-active-green)
![React](https://img.shields.io/badge/react-19-61DAFB)
![Docker](https://img.shields.io/badge/docker-compose-2496ED)


> **Click on the image below for a short youtube screener:** While the screener shows the overall concept see the documented workflow further below for a more detailed description with updated GUI elements. 

[![Xtractyl Demo](assets/thumbnail_screener.png)](https://www.youtube.com/watch?v=ZyQJqWzFoLg)

**Xtractyl** is a modular, local, human-in-the-loop framework for evaluating LLM-based extractive question answering (answering questions with exact text passages from the input). It helps you find the right model, system prompt, and question formulation before serving that exact configuration in production.


It converts input documents → HTML/DOM → pre-labels them with an LLM → enables manual review via Label Studio → and evaluates the result against a human-validated ground truth (sensitivity, specificity, PPV, NPV, each with a 95% Wilson confidence interval, and latency). Once a configuration is validated, the next step (coming soon) is to promote it to a locked, monitored extraction endpoint.




Designed for **privacy-first**, human-validated evaluation, with built-in comparison across models, prompts, and question formulations.


> **Status:** Core pipeline functional. Active development — see [Current Status & Roadmap](#️-current-status--roadmap). See [Known Limitations](#️-known-limitations) for current constraints.

---

## Not production-ready

> **Disclaimer:** This repository is in active development and is not set up
> for production. This is a deliberate prioritization, not an oversight: the
> MVP feature scope comes first, hardening for production follows (see the
> [roadmap](#-current-status--roadmap), Phase 4).
>
> **Do not use it with real patient data or in an untrusted network.** All
> bundled test data is synthetic.

Known gaps, all intentionally deferred:

- **No authentication or authorization.** The Label Studio token is only
  forwarded to Label Studio; it is not an access-control layer for Xtractyl.
- **Ports of all major services are exposed for development**, including Postgres, Redis,
  MinIO and Ollama, for development and debugging (locally and within the
  network).
- **Default credentials** in `.env.example` (for testing only).
- **No TLS** between services or towards the browser.
- **Development servers only:** Flask's built-in server (orchestrator,
  ml_backend, docling), the Vite dev server for the frontend, no production
  WSGI server, no reverse proxy.
- **The job queue is not durable and not protected.** Redis runs without
  persistence and without a password. Queued jobs are lost on a restart; an
  interrupted run can be resumed from its last finished task. 
- **No GPU configuration.** Ollama runs on CPU. A GPU setup only makes sense
  for a production system.
- **No resource limits, backup strategy or monitoring.**


## Why this matters
Xtractyl runs fully locally and does not rely on external APIs or cloud services.

Getting an LLM to extract answers from an input document is not the hard part, any model can produce some answer. The hard part is knowing whether that answer is correct and the model can be trusted (not only with its answers, but also when it says that the text does not include the answer). The extraction has to be compared across models/prompts/questions, and the model has to be re-evaluated to detect potential drift (e.g. due to changes in the distribution of your data). That's the evaluation problem Xtractyl is built around.

This matters most in regulated, data-intensive industries such as healthcare, life sciences, and public administration, where ground truth matters, black-box outputs aren't acceptable, and neither is a model whose performance is unknown.

>**Note:** Xtractyl is a research-only tool, not intended for clinical or  commercial use. All included test data is fully synthetic. See [Current Status & Roadmap](#-current-status--roadmap) for current constraints.


## Why Xtractyl — Design Philosophy

Extracting answers from unstructured (medical) documents is not primarily a technical problem — it is an evaluation problem.

Any model can produce outputs. The hard part is knowing whether those outputs are correct, understanding why they fail, and systematically improving performance while maintaining full data privacy.

Xtractyl is built around this insight. The pipeline follows a deliberate cycle:

1. **Build a ground truth** — human-validated annotations on a representative subset define what correct extraction looks like. In cases with a unique correct answer this ground truth set can be reused. For cases with no unique correct answer within the input document: review and correct a specific run's own raw LLM predictions within Label Studio (accept correct extractions when they answer the question to a sufficient degree, fix only the incorrect ones). This ground truth is anchored to that run's predictions and therefore slightly skewed; it cannot be reused to evaluate other runs, since there is no single correct answer and reruns don't need to be worded identically to be correct. But it allows for evaluating model for tasks that can be answered correctly using different passages.
2. **Optimize systematically** — system prompt, question formulation, and model selection are evaluated against the ground truth using sensitivity, specificity, PPV, NPV (each with a confidence interval), and latency metrics
3. **Scale to the full dataset** — the optimized configuration runs on the complete document collection with human-in-the-loop review to evaluate performance on a broader data set
4. **Host and monitor [Phase 4, planned]** — a validated configuration (model, system prompt, questions/labels, exact model hash) is promoted to a locked, versioned extraction endpoint with its validation results attached for provenance; automated reruns track drift over time and can withdraw a version if metrics fall below the established baseline
5. **Evaluate and iterate** — metrics and drift monitoring ensure that performance is maintained over time and across document types (can currently be done manually but will be automated in future)
6. **Connect with FHIR [Phase 3, in progress]**
This approach is designed for environments where data privacy is non-negotiable, ground truth matters, and black-box outputs are not acceptable — healthcare, life sciences, and other regulated domains.


---


## Architecture Overview

**Legend:** green = implemented (Phases 1 and 2). Blue box = Phase 3b, in progress (green nodes inside already exist). Amber = Phase 4, planned. The PDF upload in the first row and the FHIR import are two alternative ways to get documents into a project.


```mermaid
flowchart TD

%% ====== FHIR IMPORT (Phase 3b, in progress; alternative to the PDF upload in row 1) ======
subgraph ZF[" "]
direction LR
 AF[Frontend - FHIR Import] --> BF[Orchestrator] --> CF[Job Queue] --> DF[Worker FHIR] --> EF[FHIR server]
 DF --> BF
 DF --> GF[MinIO]
end

T --> ZF
ZF --> ZA2

%% ====== TOP NODE ======
T[Frontend]

%% ====== ROW 1 ======
subgraph ZA[" "]
direction LR
A1A[Frontend - Upload & Convert Docs] --> B1A[Orchestrator - prepare] --> C1A[MinIO]
A1A --> C1A[MinIO]
A1A --> B1B[Orchestrator - convert trigger] --> D1A[Job Queue] --> E1A[Worker Conversion] --> F1A[Docling]
end

T --> ZA

%% ====== ROW 2 ======
subgraph ZA2[" "]
direction LR
 A2A[Frontend - Create Project] --> B2A[Orchestrator] --> C2A[Label Studio]
end

ZA --> ZA2

%% ====== ROW 3 ======
subgraph ZA3[" "]
direction LR
 A3A[Frontend - Upload Tasks] --> B3A[Orchestrator] --> C3A[Label Studio]
end

ZA2 --> ZA3

%% ====== ROW 4 ======
subgraph ZA4[" "]
direction LR
 A4A[Frontend - Start AI]
 B4A[Orchestrator]
 C4A[Job Queue] 
 D4A[Worker Prelabel] 
 E4A[ML backend] 
 F4A[Ollama]
 G4A[Label Studio]
end

A4A --> B4A
B4A --> C4A
C4A --> D4A
D4A --> E4A
E4A --> F4A
F4A --> E4A
E4A --> G4A

ZA3 --> ZA4

%% ====== ROW 5 ======
subgraph ZA5[" "]
direction LR
 A5A[Frontend - Review AI] --> B5A[Label Studio]
end

ZA4 --> ZA5

%% ====== ROW 6 ======
subgraph ZA6[" "]
direction LR
 A6[Frontend - Get Results] --> B6A[Orchestrator] --> C6A[Label Studio]
end

ZA5 --> ZA6

%% ====== ROW 7 ======
subgraph ZA7[" "]
direction LR
 A7[Frontend - Evaluate AI] --> B7A[Orchestrator] --> C7A[Label Studio] 
end

ZA6 --> ZA7

%% ====== ROW 8 ======
subgraph ZA8[" "]
direction LR
 A8[Frontend - Evaluate Comparison/Regression/Drift] --> B8A[Orchestrator] 
end

ZA7 --> ZA8

%% ====== ROW 9 - DEPLOY (Phase 4a, planned) ======
subgraph ZA9[" "]
direction LR
 A9[Frontend - Deploy Model] --> B9[Orchestrator] --> C9[Postgres - hosted configurations] --> R9[Provisioning - model by digest]
end

ZA8 --> ZA9

%% ====== ROW 10 - USE (Phase 4b, planned) ======
subgraph ZA10[" "]
direction LR
 A10[Frontend - FHIR viewer] --> B10[Runtime service]
 B10 --> E10[Hosting Ollama]
end

C9 --> B10
R9 --> E10
EF --> B10


%% ====== STYLING ======
style ZA fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA2 fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA3 fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA4 fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA5 fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA6 fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA7 fill:#A7F3D0,stroke:#88a,stroke-width:1px;
style ZA8 fill:#A7F3D0,stroke:#88a,stroke-width:1px;

classDef built fill:#A7F3D0,stroke:#047857,stroke-width:1px;
style ZF fill:#BFDBFE,stroke:#3B82F6,stroke-width:1px;
class BF,CF,EF built;
style ZA9 fill:#FDE68A,stroke:#B45309,stroke-width:1px;
style ZA10 fill:#FDE68A,stroke:#B45309,stroke-width:1px;
  ```

---

## Features

- Keeps all your data local — no cloud processing
- Convert PDFs into structured HTML via Docling
- AI-assisted pre-labeling with local LLMs (Ollama: tested with Gemma3 12B )
- DOM-based XPath mapping and label matching
- Human validation with Label Studio
- Extract structured databases from previously unstructured data
- Built-in evaluation of AI predictions (sensitivity, specificity, PPV, NPV, each with a 95% Wilson confidence interval)
- Performance metrics (end-to-end runtime, per-document and per-question latency)
- Speed–accuracy comparison across models, prompts, and question formulations
- Modular, containerized Docker architecture

---

## Planned Features
- Broaden scope from pure PDF ingestion to FHIR ingestion (Phase 3, in progress)
- Host validated model configurations as an external extraction API, with automated reruns and rollback on metric drift (Phase 4, planned; see [Planned workflow](#planned-workflow-validation-to-hosting))



---

## Current Status & Roadmap

Vision: The main goal is to mainly read FHIR data not PDF files. Text is supposed to then reach Xtractyl from FHIR in several ways: as attachments of `DocumentReference` resources (PDF or HTML, linked via `url` or embedded as Base64 in `data`), as HTML narrative (`text.div`) inside resources such as`Composition` or `DiagnosticReport`, and as free-text fields. All of these are to be fed into the same extraction pipeline. After validating a specific model with a specific question for a specific dataset this configuration shall be hosted. This will allow a user to ask validated questions to "her" or "his" FHIR data receiving extracted answers linked back to the original and backed up by the quality metrics. Thereby the user will not only get an answer but will also get infomation about the certainty behind it.

### Phase 1 – Proof of Concept (completed)

The core pipeline is functional end-to-end: PDF ingestion, HTML conversion via Docling, DOM extraction, LLM-based pre-labelling via Ollama, human review in Label Studio, and display of results and evaluation metrics.

Current limitation: the pipeline has been validated on structurally simple PDFs. Complex layouts (multi-column, nested tables, non-standard formatting) are not yet reliably handled. Allowing to work with complex PDFs is a longterm goal, but not the primary vision (see above) of the project.

### Phase 2 – Hardening (in progress)

An e2e review with refactoring and addition of missing tests is underway.

### Phase 3 – FHIR integration (in progress)

Goal: import FHIR data into the validation pipeline and evaluate a model on FHIR-input extraction-based question answering, with the same workflow already established for PDFs.

**3a – Local FHIR test server (completed)**

- [x] HAPI server and a seed container that loads the committed synthetic data (patient transactions, document bundles, `DocumentReference` transactions and their PDFs). See `docs/fhir-test-server.md`.

**3b – FHIR import into the validation pipeline (in progress)**

- [x] Orchestrator: start endpoint (`POST /fhir/import/bundles`), status endpoint (`GET /fhir/status/<job_id>`), plan callback (`POST /fhir/callback/plan`), import table, queue push, unit tests
- [ ] Worker that plans the import and fetches the documents from FHIR
- [ ] Callbacks per file with continue response, endpoint to cancel an import
- [ ] Storage of the fetched documents in MinIO
- [ ] Assembly of one HTML document from the bundle's `Composition` (for the ground truth and the viewer) and extraction of the text for the model from it (header and section narratives, no conversion needed); shared code, also used by hosting in Phase 4
- [ ] Frontend page for the import
- [ ] Store the rule that selects the documents (resource type, filters) with the import, so that hosting can later apply the same rule
- [ ] Later: import of PDFs referenced by `DocumentReference` (needs the Docling conversion)

### Phase 4 – Model Hosting (planned)

Goal: a validated configuration is hosted, so that a user can ask a validated question to the FHIR data of one patient and receives the answer highlighted in the source document, together with the configuration version and the validation results behind it. Nothing of Phase 4 is implemented yet. The full planned workflow is described under [Planned workflow](#planned-workflow-validation-to-hosting).

**4a – Deploy (control plane)**

- A hosted configuration is one validated question (model, system prompt, question, label, parameters) evaluated against an external ground truth. Iterating with several questions per project stays possible, the final project has exactly one question.
- Table of hosted configurations in the Xtractyl database: one immutable row per configuration (exact model digest, inference stack, the FHIR selection rule, reference to the evaluation), status `provisioning` -> `ready`.
- Orchestrator endpoints: list the single-question projects with an evaluation that are not hosted yet (with metrics), and deploy one of them.
- Separate Ollama container for hosting with the exact model digest, never shared with the evaluation Ollama.

**4b – Runtime service and minimal FHIR viewer**

- Stateless runtime service, scaled horizontally together with its Ollama: reads the configuration, fetches the document of one patient from FHIR, asks the model with the same text as in the validation, checks whether the answer occurs in the document text and answers synchronously.
- Minimal FHIR viewer in the frontend: patient list, choice of a validated question, rendering of the document with highlighted answers and jumping between multiple matches.

**4c – Operations**

- Authentication and authorization before anything is reachable from outside, TLS, production servers, secrets, resource limits, backups, monitoring
- Audit trail (request ID per call and one common place where each request ends are planned from the start)

**4d – Automation**

- Rules for releasing a configuration and for suspending it, based on the confidence intervals of new measurements and not on fixed point thresholds
- Drift monitoring with regularly annotated samples of new documents, feedback from the viewer as raw material for them
- If load requires it: an inference engine with higher throughput (e.g. vLLM), which must then also be integrated into the validation, because the final validation has to run on the stack that is hosted
 
---

## Planned workflow: validation to hosting

The complete intended workflow. Each step names its phase; steps of Phase 3b and Phase 4 are not finished yet, see [Current Status & Roadmap](#current-status--roadmap).

1. **Get documents** — upload PDFs (Phase 1, implemented) or import a sample of FHIR document bundles by date range (Phase 3b, in progress).
2. **Iterate** — create projects with one or several questions, pre-label with a model, review in Label Studio, compare models, prompts and questions (Phase 1, implemented). An external ground truth can be pre-labelled with a different model than the one under test, which speeds up its creation without anchoring the reviewers on the model under test.
3. **Final validation** — create a project with exactly one question and evaluate it against an external ground truth (Phase 1, implemented). 
4. **Deploy** — pick such a project in the frontend. The orchestrator writes an immutable row to the table of hosted configurations, and the model with the exact digest is provided to the hosting Ollama (Phase 4a).
5. **Use** — in a minimal FHIR viewer the user picks a patient and a validated question. The runtime service fetches the document with the stored selection rule, asks the model and returns the document and the answer, which the viewer highlights; only answers that are found in the text are used (Phase 4b).
6. **Operate** — authentication and authorization, TLS, audit trail, production servers (Phase 4c).
7. **Monitor and iterate** — new documents are annotated regularly and evaluated with the same configuration (drift), configurations are released or suspended by rules, feedback from the viewer feeds the annotation (Phase 4d).

### Request in the viewer (Phase 4b)

1. The viewer lists the patients and the `ready` configurations with their metrics, both via the runtime service.
2. The user picks a patient and a question. The viewer sends the configuration ID and the patient only; prompt, model and parameters are never taken from the client.
3. The runtime service loads the configuration, applies the stored selection rule to this patient, extracts the text exactly as in the validation and asks the model.
4. It answers synchronously with the document, the answer, whether the answer occurs in the document text, the FHIR `versionId` and the configuration version. "Not in the text" is an explicit state, and an answer that cannot be found in the text is not offered as a result.
5. The viewer renders the document in a sandboxed iframe, highlights all occurrences of the answer and jumps between them.
 

### What has to be identical between validation and hosting

The metrics evaluate the answer of the model, so the model has to receive the same input in hosting as in the validation: the same text (assembly and text extraction from the bundle are shared code), the same model digest, prompt and parameters (no prefix caching across requests, as its effect on the results cannot be ruled out). The search of the answer in the document only helps to find it and is not part of what is validated. Identical hardware is not required, the validation is statistical.


---

## Known Limitations
- Complex/long PDFs not yet reliably handled — see [Current Status & Roadmap](#️-current-status--roadmap)
- Label Studio requires a brief internet connection on startup, see github issue for a manual workaround ([upstream issue](https://github.com/HumanSignal/label-studio/issues/9086#issuecomment-3817949828))
- No authentication in Xtractyl itself: currently it is meant for on-premise use in a team that trusts each other (authentication will be added in future) 

---

## Project Management & Collaboration

see CONTRIBUTING.md for further details on how to contribute.

---

## Setup

### 1. Requirements
Before installing Xtractyl, ensure you have the following installed on your system

- **GIT** 
- **Docker** 

### 2. Installation
Clone the repository:
git clone https://github.com/Xtractyl/xtractyl.git

Create a file named .env in the xtractyl folder (the .env.example file in /xtractyl is a template)

Create a file named .env in root/frontend/src (the .env.example file in xtractyl/frontend/src is a template)

For testing you can simply rename the .env.example files to .env (this will use default passwords and ports)

>**Warning:** The build currently downloads *all* Docling models (several GB) to ensure full offline functionality. This can be changed to the specific use case via modification of the file docker/docling/Dockerfile at the line: RUN docling-tools models download --all -o /opt/docling-models.

Then start the Docker containers from the xtractyl folder with:
docker compose up --build

Access the frontend via your browser at http://localhost:5173/ following the workflow shown below under Usage

### 3. Admin UIs

Two additional admin interfaces are available once the stack is running:

- **pgAdmin** (Postgres admin UI): `http://localhost:5050` — login with credentials from `.env`, then add a server connection in pgAdmin using the `postgres_xtractyl` credentials from `.env`
- **MinIO Console** (object storage UI): `http://localhost:9001` — login with `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` from `.env`


---

## API Documentation (OpenAPI / Swagger)

Automatically generated OpenAPI documentation using `flask-pydantic-spec` is available for the orchestrator and the ml_backend. worker_prelabel, worker_conversion and worker_fhir have no HTTP routes (queue consumers only) and therefore cannot have OpenAPI docs; docling will get them once its layering work (see Roadmap, Phase 2) is complete.


When the containers are running, the documentation is available at:

http://localhost:5001/apidoc/swagger for the orchestrator
http://localhost:6789/apidoc/swagger for the ml_backend

Each backend container exposes its own OpenAPI documentation on its respective port.

### How it works

- OpenAPI schemas are generated from Pydantic request and error contracts.
- Only endpoints using `@spec.validate(...)` are included in the documentation.
- The request is validated before the route runs: an invalid request is answered by the library itself with HTTP 422 and a list of the pydantic errors, not with the `ErrorResponse` of the route (hopefully documentation only will be allowed in a future version of flask-pydantic-spec).

To document a new endpoint:

1. Add `@spec.validate(...)`
2. Provide a Pydantic request model
3. Provide response status codes mapped to `ErrorResponse`
4. Restart the container

The endpoint will automatically appear in Swagger.

---


### 4. Testing

#### Smoke tests (pytest)

Included:
- orchestrator
- frontend
- ml_backend
- labelstudio 
- postgres (indirectly via labelstudio which depends on it)
- job_queue
- ollama
- worker_prelabel, worker_conversion, worker_fhir (only checks that the container is running)

Explicitly not included
	- docling (excluded because smoke tests are integrated in CI and docling models are too large for that)

Not included because it runs forever
	- worker_prelabel (endless loop; no health endpoint; would require a special “smoke mode”)
	- worker_conversion (endless loop; no health endpoint; would require a special "smoke mode")
	- worker_fhir (endless loop; no health endpoint; would require a special "smoke mode")
	- cleanup (endless loop; no health endpoint; would require a special "smoke mode")
   
```bash
make deps
make up
make smoke
make down
```

#### Unit tests (pytest)
Currently in implementation: the orchestrator, worker_prelabel, ml_backend and the frontend have unit tests. When adding new backend unit tests they need a build (e.g. via ```bash docker compose up --build orchestrator```) prior to using them as opposed to frontend unit tests [the frontend has a bind mount].

```bash
make deps
make unit-orchestrator
make unit-worker_prelabel
make unit-ml_backend
```

Note: Unit tests for the evaluation metrics cover the 95th percentile of the task times, the counting of TP/FP/FN/TN for every combination of ground truth and prediction (see "How predictions are counted") and the full output of the metrics calculation (per-label and micro sensitivity, specificity, PPV, NPV with Wilson confidence intervals, per-task results and performance) for an independent data set that was calculated by hand. The data-driven tests read their cases from orchestrator/tests/unit/domain/utils/data/ (positive/ for expected outputs, negative/ for expected errors). Other current unit tests cover API route contracts, request/response validation, and error handling (orchestrator); contracts, error handling on task and run level, retries of orchestrator calls and validation of the queue payload (worker_prelabel); the Ollama interaction including the context limit, the predict route and the predict domain (ml_backend). The run status logic (task results, derived run status, cancel, resume) and the Redis retry loop of the worker_prelabel are not covered by tests yet.



#### Managing Python dependencies (lock files)

Each Python service (`orchestrator`, `worker_prelabel`, `ml_backend`, `worker_conversion`,
`worker_fhir`) has a single dependency file: `docker/<service>/requirements.lock.txt`. It is
fully pinned (runtime and test dependencies together, including transitive
dependencies) and is the only file the Dockerfile installs from. There is no
separate `requirements.txt` or test-requirements file anymore.

**To add or update a package:**

1. Add a new line for the package to `requirements.lock.txt`, without a
   version pin (e.g. just `pytest-cov`). If you're updating an existing
   pinned package on purpose, remove its version pin instead of editing the
   number by hand.
2. Re-build the container (to copy requirements.lock.txt, backend containers usually
   currently do not have a bind mount)
3. Re-resolve and re-freeze it in a container matching the service's base
   image (see the `FROM` line in `docker/<service>/Dockerfile`), so
   resolution matches the real build environment:
   
   ```bash
   docker run --rm \
     -v "$(pwd)/docker/<service>:/app" \
     -w /app \
     <base-image-from-Dockerfile> \
     sh -c "pip install -r requirements.lock.txt -q && pip freeze > requirements.lock.txt"
   ```

   e.g. for ml_backend:

   ```bash
      docker run --rm \
   -v "$(pwd)/docker/ml_backend:/app" \
   -w /app \
   mcr.microsoft.com/playwright/python@sha256:0ff30156b1035e3bc24d92f67fb57e86bd1fef126b544f32c699ce1ae9b3b692 \
   sh -c "pip install -r requirements.lock.txt -q && pip freeze > requirements.lock.txt"
      ```

4. Check `git diff docker/<service>/requirements.lock.txt` before committing.
   Only the package(s) you intentionally unpinned — plus any of their new
   transitive dependencies — should change. If unrelated packages also show
   version changes, something upstream moved between your last freeze and
   now; review those changes deliberately rather than committing them
   silently.


#### Frontend unit tests (Vitest)

Test tooling (Vitest, React Testing Library, jsdom) is a `devDependency` in
`frontend/package.json`, so it is installed automatically by the frontend
container's existing `npm install` step, which runs each time the container
starts (see `docker/frontend/Dockerfile`) — no separate setup required.
 
Test files live next to the code they test (co-location), e.g.:

Run via Make (mirrors CI, spins up a throwaway container so it works even
without `docker compose up` running first):
```bash
make unit-frontend
```

Or directly inside an already-running frontend container:
```bash
 docker compose exec frontend npm run test
```
 
 Or in watch mode while developing:
```bash
 docker compose exec frontend npm run test:watch
```

#### Integration tests (pytest)
Planned next.

#### E2E tests
Planned next.

### 5. Local development (live code mounts + debugger)

By default the Python services run the code baked into their images, so every
code change needs a rebuild. For faster iteration, `docker-compose.dev.yml`
bind-mounts the source of `orchestrator`, `ml_backend`, `worker_prelabel`,
`worker_conversion`, `worker_fhir`, `docling` and `cleanup` into the containers (the frontend
already has a bind mount) and starts a [debugpy](https://github.com/microsoft/debugpy)
server in each of them. debugpy is installed when the container starts and is
not part of the lock files or the images.

Requirements: Docker Compose >= 2.24, and for debugging VS Code with the
Python Debugger extension, opened at the repository root.

#### Commands

```bash
make dev-up        # start the stack with live mounts and debug servers
make dev-restart   # apply code changes (all services, or: make dev-restart S=orchestrator)
make dev-build     # only after changes to requirements or Dockerfiles
make dev-down      # stop everything
```

There is no auto-reload: edits take effect when a service is restarted.

#### Debugging a service

1. Run `make dev-up`.
2. Open the repository root in VS Code and set a breakpoint (click left of the
   line number).
3. In the Run and Debug panel (`F5`) select the matching attach configuration,
   e.g. "Attach orchestrator", and start it. The service keeps running; it does
   not wait for the debugger.
4. Trigger the action in the frontend. Execution stops at the breakpoint, and
   you can inspect variables, evaluate expressions in the Debug Console and step
   through the code.
5. After `make dev-restart`, attach again. Breakpoints are kept.

`.vscode/launch.json` contains one configuration per service. Debug ports are
bound to localhost only:

| Service | Port | Local folder |
|---|---|---|
| orchestrator | 5678 | `orchestrator` |
| ml_backend | 5679 | `ml_backend` |
| worker_prelabel | 5680 | `worker_prelabel` |
| worker_conversion | 5681 | `worker_conversion` |
| cleanup | 5682 | `orchestrator` |
| docling | 5683 | `docling` |
| worker_fhir | 5684 | `worker_fhir` |

A paused process still runs into timeouts (e.g. `LLM_TIMEOUT`). In dev mode,
logs stay inside the containers; use `docker compose logs -f <service>`.

#### Inspecting objects in the Debug Console

`dev/` is mounted read-only at `/dev_tools` and is on `PYTHONPATH`.

You can add your helper functions there, e.g. a helper function named "print_db_table"
in a file dev_helpers.py. In the debugger console you can use them e.g.

```python
from dev_helpers import print_db_table

print_db_table(run_repo, "prelabelling_runs")
```

When you update the helper functions code during debugging, update them
in the container via e.g.

`import importlib, dev_helpers; importlib.reload(dev_helpers)`



#### Switching back

The dev and the normal setup are two configurations of the same containers, so
only one of them runs at a time. The images are not rebuilt in dev mode and
still contain the code from their last build. 
If you did not add any changes to the code, you can go back to the normal setup via `docker compose up`. If you added changes to the code, go back to the normal setup via e.g. `docker compose up --build orchestrator worker_prelabel -d`, when the changes only affected the orchestrator and the worker_prelabel. Then `docker compose up` to recreate all other containers without dev mounts as well. Doing this before committing also verifies that the change works from the image alone, without the mounts. 

---


## Usage

1. **Open the frontend**  
	Go to: [http://localhost:5173]


2. **Upload your docs** (PDF → HTML conversion)  

   Page: **Import Docs** (`/`)  
   - type in a project name
   - Browse PDFs and click **Upload & Convert**  

### Upload Page

![Upload Tasks 0](assets/upload_tasks_0.png)
![pload Tasks 1](assets/upload_tasks_1.png)


3. **Create a new project** in Label Studio  

   Page: **Create Project** (`/project`)  
   - Save your Label Studio token:
      click on "Get your legacy token" and create a user account for label studio
      in label studio go to http://localhost:8080/organization and enable the legacy token via the API Tokens setting go on http://localhost:8080/user/account then and copy the legacy token to your xtractyl tab and click "Save Token"
   - Select the project you uploaded PDFs to
   - Type in questions (one per line), and labels for each question (one per line
      and in the same order as the questions) OR copy them from a ground truth project you have created before
   - Create the project via the "Create project" button
   - You will then be informed with which prior projects your new project will be linked (if any). 
      1. It will be automatically linked for Comparison with other projects with the exact same documents and labels (identical label names and identical combination of labels). 
      2. It will be automatically linked for Regression with other projects with the exact same documents and labels (identical label names and identical combination of labels), identical questions and identical model and system prompt (model and system prompt will be chosen later by you, so the list of projects linked for Regression will include those prior projects that will be linked in case you choose the identical model and system prompt later on).
      3. It will be automatically linked for Drift with other projects with NO overlap in documents but identical labels (identical label names and identical combination of labels), identical questions and identical model and system prompt (model and system prompt will be chosen later by you, so the list of projects linked for Drift will include those prior projects that will be linked in case you choose the identical model and system prompt later on).
   - You can either "Confirm and create project" when you intended to link it with the projects shown, or go" Back to edit" or "Cancel and delete project" (this will remove the entire projects including the uploaded and converted PDFs) 

### Create Project Page
![Create Project Page 0](assets/create_project_0.png)
![Create Project Page 1](assets/create_project_1.png)
![Create Project Page 2](assets/create_project_2.png)
![Create Project Page 3](assets/create_project_3.png)
![Create Project Page 4](assets/create_project_4.png)
![Create Project Page 5](assets/create_project_5.png)
![Create Project Page 6](assets/create_project_6.png)

4. **Upload your tasks into the project**  

   Page: **Upload Tasks** (`/tasks`)  
   - Pick the project from the dropdown
   - and click "Upload HTML Tasks"


### Upload Tasks Page
![Upload Tasks Page 0](assets/upload_tasks_0.png)
![Upload Tasks Page 1](assets/upload_tasks_1.png)


5. **Start AI prelabeling**  

   Page: **Start AI** (`/prelabelling`)  
   - Download an LLM (using the official model names from the linked ollama page)
   - After downloading a new model reload the page to make it available
   - Select your project
   - Select a model from the dropdown list
   - Enter a system prompt to advise the model for literal extraction (you see a suggestions
      under "Show example")
     > **Caution:** The instruction `- If there is NO matching passage: respond with <<<NO_MATCH>>>.` must be included in the system prompt, otherwise true negatives are not marked correctly and evaluation metrics will be skewed.
   - Click the "Start prelabeling button"
   - The progress is shown while the run is processed; a note tells you how it ended
   - Use the cancel button to stop a run; it stops after the task that is currently being processed
   - A cancelled, failed or incomplete run is resumed by starting it again for the same project with the **same model and the same system prompt**. If they differ, the error message shows the original values. Tasks that already have predictions in Label Studio are not processed again


### Start AI Page
![Start AI Page 0](assets/start_AI_0.png)
![Start AI Page 1](assets/start_AI_1.png)


6. **Review the AI** 

   Page: **Review AI** (`/review`)  
   - Click the "Open Label Studio" to go to a to an overview of your label studio projects
   - Click on your project and
   - Validate/correct predictions for your files (in case you did not wait till prelabelling was finished, you have to reload to see the predictions added over time) and submit the changes


### Review AI 
> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Review AI Page](assets/review_0.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Review AI 1](assets/review_1.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Review AI 2](assets/review_2.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Review AI 3](assets/review_3.png)


7. **Results Page** 

   Page: **Get Results** (`/results`)  
   - Pick your project 
   - Click "Submit" to get the results as a table. Results are only available for a run that finished successfully; a cancelled, failed or incomplete run has to be resumed first




### Get Results 
![Get results 0](assets/get_results_0.png)
> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Get results 1](assets/get_results_1.png)





8. **Evaluate the AI** (`/evaluate`)  
   - Enter the label studio token
   - Optional: Export a new set as ground truth, select the project and name the new ground truth project (the project to be made ground truth has to have submitted annotations in label studio)
   - Select a project with your ground truth information
   - Select a project to compare against the ground truth 
   - Click "Run Evaluation"
   - Get metrics (Sensitivity, Specificity, PPV, NPV, each with a 95% confidence interval) on an overall basis and per question/label
   - Get a per task (per PDF document) overview with ground truth answer, predicted answer and raw LLM answer
   - Get performance metrics (time per task [per PDF document], LLM time per tasks, time per question, LLM time per question etc.)


### Evaluate the AI 
> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Evaluate AI 0](assets/evaluation_0.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Evaluate AI 1](assets/evaluation_1.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Evaluate AI 2](assets/evaluation_2.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Evaluate AI 3](assets/evaluation_3.png)


### How predictions are counted

Every (document, label) pair is compared by literal string equality (case and whitespace sensitive):

| Ground truth | Prediction | Counted as |
|---|---|---|
| value | same value | TP |
| value | different value | FP and FN |
| value | `<<<NO_MATCH>>>` | FN |
| value | empty or missing | FP and FN |
| none | value | FP |
| none | `<<<NO_MATCH>>>` | TN |
| none | empty or missing | FP |

A wrong value or an empty or missing prediction counts as a wrong answer (FP), and a missed correct value also as a FN, so the four counts do not add up to the number of pairs. A label without a ground truth value only counts as TN if the model answered with the literal `<<<NO_MATCH>>>` (see the caution about the system prompt above).

- Sensitivity = TP / (TP + FN)
- Specificity = TN / (TN + FP)
- PPV (positive predictive value) = TP / (TP + FP)
- NPV = TN / (TN + FN)

Each metric comes with a 95% Wilson confidence interval, calculated with z = 1.96 (the usual approximation for the 95% level). A metric whose denominator is 0 is undefined and shown as "—". The intervals assume independent (document, label) pairs, which does not hold perfectly for the overall (micro) values, because the labels of one document can be correlated; this is tolerated.

9. **Monitor Evaluation Drift/Regression over Time for a Standard Set** (`/evaluationdrift`)  
   - Choose your project
   - Use the tabs to either show evaluations against an "external" or "internal" ground truth
   - Use the tabs to either show your project compared with  comparison projects (identical documents, identical labels [including identical combination of labels]) or compared with regression projects (identical document, identical labels [including identical combination of labels], identical questions, identical system prompt and identical model) or compared with drift projects (NO overlap in documents, identical labels [including identical combination of labels], identical questions, identical system prompt and identical model)
   - Click on a row in the table to see the metrics separately for each label

### Evaluation Drift 
![Evaluation Drift 0](assets/evaluation_drift_0.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Evaluation Drift 1](assets/evaluation_drift_1.png)

> THE FOLLOWING IMAGE SHOWS SYNTHETIC DATA ONLY AND IS AN EXAMPLE FOR RESEARCH USE 
![Evaluation Drift 2](assets/evaluation_drift_2.png)


### Coming Soon

10. **FHIR integration**
   - see above for further explanation
11. **Host a validated model** (`/hosting`) 
   - Promote a validated configuration from Evaluate AI to a locked, versioned extraction endpoint


---

## 🧹 Code quality (integrated into CI)


### Installation

1. Install NVM and Python on your system

   e.g. for NVM
   ```bash 
   curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
   ```

   e.g. for Python
   ```bash
   brew install python
   ```

2. Install Ruff for Python linting (local installation in system root outside docker)

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ruff
   ```

3. Install Node for JS linting (reads frontend/.nvmrc for the correct version)

   ```bash
   cd frontend
   nvm install
   nvm use
   ```

### Usage

### Python linting with ruff (from repository root)

```bash
source .venv/bin/activate
ruff format .
ruff check .
ruff check . --fix
```

### JS linting with eslint (from frontend/)
```bash
cd frontend
nvm use
npx eslint .
```

### JS formatting with prettier (from frontend/)
```bash
cd frontend
nvm use
npx prettier --check .
npx prettier --write .
```

### Tests 

#### Smoke tests
```bash
make deps
make up
make smoke
make down
```

#### Unit tests 
```bash
make deps
make unit-orchestrator
make unit-worker_prelabel
make unit-worker_conversion
make unit-ml_backend
make unit-frontend
```
---

## Database migrations (Alembic)



To create a new migration (when you do not want to install alembic outside the container):

1. make the changes in `orchestrator/db/models.py`

2. ```docker compose up --build orchestrator``` (to write the new models.py into the container)

3. ```docker exec -it orchestrator alembic revision --autogenerate -m "Describe changes made"``` (to create a new version in alembic/versions/)

4. ```docker compose up --build orchestrator``` (to copy new version into container and adopt the changes in DB; migrations run automatically on container rebuild via `alembic upgrade head`)

 ---

## Versioning (SemVer)

This project uses Semantic Versioning (SemVer) with the format:

MAJOR.MINOR.PATCH

The version is stored in the root file `VERSION`.

Rules:

- PATCH: Bug fixes or internal changes that do not affect external behavior.
  Example: logging fixes, internal refactoring, test fixes.

- MINOR: Backward-compatible functional changes.
  Example: new features, new endpoints, extended functionality.

- MAJOR: breaking changes only after 1.0.0 (stable API).

  Example: API contract changes, data format changes, removal of functionality.

Note: While the major version is 0 (0.y.z), breaking changes may occur and are communicated via MINOR version bumps.

Version bump policy:

- Any change outside of `README.md` or `assets/` requires a version bump.
- The version bump must be included in the same Pull Request as the change.
- Git tags and GitHub releases are created automatically from the VERSION file.

Example:

VERSION
0.7.0 → 0.8.0

---

## Logging

1) Default mode (safe logs)
	•	enabled by default
	•	logs exclude sensitive data
	•	logs are written to:
	•	stdout / stream
	•	logs/ directory

2) Dev mode (debug artifacts)
	•	enabled only when explicitly requested
	•	logs may include sensitive data
	•	debug logs are written only to:
	•	data/logs/... (alongside evaluation / result artifacts)
	•	debug logs are never written to stdout or logs/

```bash 
DEBUG_ARTIFACTS=1 docker compose up
```

---

## Additional Documentation
For more details on how to use Label Studio (e.g. reviewing annotations, submitting, filtering), visit:
https://labelstud.io/guide

---

## License

Xtractyl is licensed under the **Xtractyl Non-Commercial License v1.2**.  
You are free to use, copy, modify, and distribute this software **only for non-commercial purposes**.  
Any commercial use requires a separate commercial license from the copyright holders.

**No Commercial Use Allowed Without Permission**  
See the [LICENSE](LICENSE) file for full terms.

---

## Disclaimer / Licensing & Attribution


This project is a private, non-commercial initiative developed independently during personal time.  
It has no connection to any employer or professional affiliation and is provided as-is for research and experimentation.

This project is released under the **Xtractyl Non-Commercial License v1.2**. Please refer to the [LICENSE](LICENSE) file for the full license text.
Xtractyl incorporates the following open-source components:

- [Label Studio](https://github.com/heartexlabs/label-studio) — Apache-2.0 License  
- [Docling](https://github.com/docling/docling) — MIT License  
- [Ollama](https://github.com/ollama/ollama) — MIT License  
- Local LLMs such as Gemma, which are subject to their own license terms from the respective model providers (e.g., Google)

Xtractyl will read FHIR® data in future. FHIR® is the registered trademark of Health Level Seven International (HL7). 
Xtractyl is an independent project and is not affiliated with, or approved or sponsored by, HL7.


