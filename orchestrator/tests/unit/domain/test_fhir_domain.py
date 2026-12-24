# orchestrator/tests/unit/domain/test_fhir_domain.py
from datetime import date

import pytest
from db.models import FhirImport
from domain.errors import (
    AlreadyExists,
    ExternalServiceError,
    InvalidState,
    NotFound,
    ValidationFailed,
)
from domain.fhir import (
    cancel_fhir_import,
    discard_fhir_import,
    get_fhir_import_status,
    handle_fhir_plan_callback,
    list_fhir_queries,
    start_fhir_bundle_import,
)
from domain.models.fhir import (
    CancelFhirImportCommand,
    DiscardFhirImportCommand,
    FhirImportStatusCommand,
    FhirPlanCallbackCommand,
    StartFhirBundleImportCommand,
)

from tests.unit.fakes.fhir_import_repository import FakeFhirImportRepo
from tests.unit.fakes.fhir_query_registry import FakeFhirQueryRegistry, make_query
from tests.unit.fakes.queue import FakeFhirBundleImportQueue
from tests.unit.fakes.storage import FakeStorage


def make_cmd(**overrides):
    values = {
        "project": "my_project",
        "query_key": "all_document_bundles",
        "date_from": date(2018, 1, 1),
        "date_to": date(2018, 12, 31),
        "max_sample_size": 50,
        "min_sample_size": 10,
    }
    values.update(overrides)
    return StartFhirBundleImportCommand(**values)


def make_registry(*queries):
    return FakeFhirQueryRegistry(queries or [make_query()])


def test_start_creates_project_import_row_and_queues_job():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue()

    result = start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue, registry=make_registry())

    assert result == {"job_id": 1, "status": "planning"}
    assert repo.projects["my_project"].source == "fhir_html"
    row = repo.fhir_imports[1]
    assert row.project == "my_project"
    assert (row.date_from, row.date_to) == (date(2018, 1, 1), date(2018, 12, 31))
    assert (row.max_sample_size, row.min_sample_size) == (50, 10)
    assert row.query_key == "all_document_bundles"
    assert row.query_definition == make_query().model_dump()
    assert row.status == "planning"
    assert queue.pushed == [
        {
            "job_id": 1,
            "project": "my_project",
            "date_from": "2018-01-01",
            "date_to": "2018-12-31",
            "max_sample_size": 50,
            "min_sample_size": 10,
            "query": make_query().model_dump(),
        }
    ]


def test_start_commits_before_queueing():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue()
    commits_at_push = []
    original_push = queue.push_fhir_bundle_import_job

    def spy(**kwargs):
        commits_at_push.append(repo.commits)
        original_push(**kwargs)

    queue.push_fhir_bundle_import_job = spy

    start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue, registry=make_registry())

    assert commits_at_push == [1]


def test_start_rejects_existing_project():
    repo = FakeFhirImportRepo(existing_projects={"my_project"})
    queue = FakeFhirBundleImportQueue()

    with pytest.raises(AlreadyExists):
        start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue, registry=make_registry())

    assert repo.fhir_imports == {}
    assert queue.pushed == []


def test_start_rejects_unknown_query_without_creating_anything():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue()

    with pytest.raises(NotFound) as exc:
        start_fhir_bundle_import(
            make_cmd(query_key="does_not_exist"), repo=repo, queue=queue, registry=make_registry()
        )

    assert exc.value.code == "FHIR_QUERY_NOT_FOUND"
    assert repo.projects == {}
    assert repo.fhir_imports == {}
    assert queue.pushed == []


def test_start_rejects_query_with_another_source_than_fhir_html():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue()
    registry = make_registry(make_query(key="pdf_bundles", source="fhir_pdf"))

    with pytest.raises(ValidationFailed) as exc:
        start_fhir_bundle_import(
            make_cmd(query_key="pdf_bundles"), repo=repo, queue=queue, registry=registry
        )

    assert exc.value.code == "FHIR_QUERY_WRONG_SOURCE"
    assert repo.projects == {}
    assert repo.fhir_imports == {}
    assert queue.pushed == []


def test_start_stores_a_copy_of_the_query_as_it_was_at_start():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue()
    registry = make_registry(make_query(key="other_query", name="Other query"))

    start_fhir_bundle_import(
        make_cmd(query_key="other_query"), repo=repo, queue=queue, registry=registry
    )

    row = repo.fhir_imports[1]
    assert row.query_key == "other_query"
    assert row.query_definition["name"] == "Other query"
    assert queue.pushed[0]["query"] == row.query_definition


def test_start_removes_project_again_when_queueing_fails():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue(fail=True)

    with pytest.raises(ExternalServiceError):
        start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue, registry=make_registry())

    assert repo.deleted_projects == ["my_project"]
    assert "my_project" not in repo.projects
    assert repo.fhir_imports == {}
    # one commit for the created rows, one for their removal
    assert repo.commits == 2


def test_status_returns_import_state():
    repo = FakeFhirImportRepo()
    repo.fhir_imports[7] = FhirImport(
        id=7,
        project="my_project",
        query_key="all_document_bundles",
        status="importing",
        total_files=50,
        imported_files=12,
        candidates_found=312,
        error=None,
    )

    result = get_fhir_import_status(FhirImportStatusCommand(job_id=7), repo=repo)

    assert result == {
        "job_id": 7,
        "status": "importing",
        "query_key": "all_document_bundles",
        "total_files": 50,
        "imported_files": 12,
        "candidates_found": 312,
        "error": None,
    }


def test_status_of_job_still_planning_has_no_total_yet():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo)

    result = get_fhir_import_status(FhirImportStatusCommand(job_id=job_id), repo=repo)

    assert result["status"] == "planning"
    assert result["total_files"] is None
    assert result["candidates_found"] is None


def test_status_unknown_job_raises_not_found():
    repo = FakeFhirImportRepo()

    with pytest.raises(NotFound) as exc:
        get_fhir_import_status(FhirImportStatusCommand(job_id=99), repo=repo)

    assert exc.value.code == "FHIR_IMPORT_NOT_FOUND"


def test_list_queries_returns_summaries_without_the_search_definition():
    registry = make_registry(make_query(), make_query(key="second", name="Second"))

    result = list_fhir_queries(registry)

    assert [query["key"] for query in result["queries"]] == ["all_document_bundles", "second"]
    assert set(result["queries"][0]) == {"key", "name", "description", "source"}


# --- plan callback ---


def make_import(repo, min_sample_size=1, max_sample_size=5):
    return repo.create_fhir_import(
        "my_project",
        date(2017, 9, 1),
        date(2017, 9, 30),
        max_sample_size,
        min_sample_size,
        "all_document_bundles",
        make_query().model_dump(),
    )


def make_plan(job_id, **overrides):
    values = {
        "job_id": job_id,
        "success": True,
        "candidates_found": 2,
        "sampling_seed": None,
        "identifiers": ["id-1", "id-2"],
    }
    values.update(overrides)
    return FhirPlanCallbackCommand(**values)


def test_plan_full_survey_creates_files_and_starts_importing():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo, min_sample_size=1, max_sample_size=5)

    result = handle_fhir_plan_callback(make_plan(job_id, sampling_seed="42"), repo=repo)

    assert result == {"status": "ok", "continue": True}
    row = repo.fhir_imports[job_id]
    assert row.status == "importing"
    assert row.total_files == 2
    assert row.candidates_found == 2
    assert row.sampling_seed is None
    assert repo.files == [
        {"project": "my_project", "filename": "id-1.html", "fhir_identifier": "id-1"},
        {"project": "my_project", "filename": "id-2.html", "fhir_identifier": "id-2"},
    ]


def test_plan_sampled_import_keeps_the_seed():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo, max_sample_size=1)

    result = handle_fhir_plan_callback(
        make_plan(job_id, candidates_found=2, sampling_seed="42", identifiers=["id-1"]),
        repo=repo,
    )

    assert result == {"status": "ok", "continue": True}
    row = repo.fhir_imports[job_id]
    assert row.status == "importing"
    assert row.total_files == 1
    assert row.candidates_found == 2
    assert row.sampling_seed == "42"
    assert [f["fhir_identifier"] for f in repo.files] == ["id-1"]


def test_plan_below_minimum_fails_the_import_without_creating_files():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo, min_sample_size=3)

    result = handle_fhir_plan_callback(make_plan(job_id), repo=repo)

    assert result == {"status": "ok", "continue": False}
    row = repo.fhir_imports[job_id]
    assert row.status == "failed"
    assert row.error == "found 2 candidates, minimum 3 required"
    assert row.candidates_found == 2
    assert repo.files == []


def test_plan_without_any_candidate_fails_the_import():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo)

    result = handle_fhir_plan_callback(
        make_plan(job_id, candidates_found=0, identifiers=[]), repo=repo
    )

    assert result == {"status": "ok", "continue": False}
    assert repo.fhir_imports[job_id].status == "failed"
    assert repo.fhir_imports[job_id].error == "found 0 candidates, minimum 1 required"


def test_plan_reported_failure_fails_the_import_with_the_workers_error():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo)

    result = handle_fhir_plan_callback(
        make_plan(
            job_id, success=False, error="HAPI unreachable", candidates_found=None, identifiers=[]
        ),
        repo=repo,
    )

    assert result == {"status": "ok", "continue": False}
    row = repo.fhir_imports[job_id]
    assert row.status == "failed"
    assert row.error == "HAPI unreachable"
    assert repo.files == []


def test_plan_reported_failure_without_message_gets_a_default_error():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo)

    handle_fhir_plan_callback(
        make_plan(job_id, success=False, candidates_found=None, identifiers=[]), repo=repo
    )

    assert repo.fhir_imports[job_id].error == "planning failed"


def test_plan_with_wrong_number_of_identifiers_fails_the_import():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo, max_sample_size=2)

    result = handle_fhir_plan_callback(
        make_plan(job_id, candidates_found=5, sampling_seed="42", identifiers=["id-1"]),
        repo=repo,
    )

    assert result == {"status": "ok", "continue": False}
    row = repo.fhir_imports[job_id]
    assert row.status == "failed"
    assert row.error == "planned 1 bundles, expected 2"
    assert row.candidates_found == 5
    assert repo.files == []


def test_plan_sampled_without_seed_fails_the_import():
    repo = FakeFhirImportRepo()
    job_id = make_import(repo, max_sample_size=1)

    result = handle_fhir_plan_callback(
        make_plan(job_id, candidates_found=2, sampling_seed=None, identifiers=["id-1"]),
        repo=repo,
    )

    assert result == {"status": "ok", "continue": False}
    assert repo.fhir_imports[job_id].status == "failed"
    assert "seed" in repo.fhir_imports[job_id].error
    assert repo.files == []


@pytest.mark.parametrize("status", ["cancelled", "failed"])
def test_plan_for_finished_import_changes_nothing_and_stops_the_worker(status):
    repo = FakeFhirImportRepo()
    job_id = make_import(repo)
    repo.fhir_imports[job_id].status = status

    result = handle_fhir_plan_callback(make_plan(job_id), repo=repo)

    assert result == {"status": "ok", "continue": False}
    assert repo.fhir_imports[job_id].status == status
    assert repo.fhir_imports[job_id].total_files is None
    assert repo.files == []


@pytest.mark.parametrize("status", ["importing", "done"])
def test_plan_twice_is_rejected(status):
    repo = FakeFhirImportRepo()
    job_id = make_import(repo)
    repo.fhir_imports[job_id].status = status

    with pytest.raises(InvalidState) as exc:
        handle_fhir_plan_callback(make_plan(job_id), repo=repo)

    assert exc.value.code == "FHIR_IMPORT_NOT_PLANNING"
    assert repo.files == []


def test_plan_unknown_job_raises_not_found():
    repo = FakeFhirImportRepo()

    with pytest.raises(NotFound) as exc:
        handle_fhir_plan_callback(make_plan(99), repo=repo)

    assert exc.value.code == "FHIR_IMPORT_NOT_FOUND"


def make_planned_import(repo, status):
    repo.create_project("my_project", source="fhir_html")
    job_id = make_import(repo)
    repo.create_fhir_file("my_project", "id-1.html", "id-1")
    repo.fhir_imports[job_id].status = status
    return job_id


@pytest.mark.parametrize("status", ["planning", "importing"])
def test_cancel_sets_status_cancelled(status):
    repo = FakeFhirImportRepo()
    job_id = make_planned_import(repo, status)

    result = cancel_fhir_import(CancelFhirImportCommand(job_id=job_id), repo=repo)

    assert result == {"job_id": job_id, "status": "cancelled"}
    assert repo.fhir_imports[job_id].status == "cancelled"
    # the rows stay until the import is discarded
    assert "my_project" in repo.projects
    assert len(repo.files) == 1


@pytest.mark.parametrize("status", ["done", "failed", "cancelled"])
def test_cancel_of_finished_import_is_rejected(status):
    repo = FakeFhirImportRepo()
    job_id = make_planned_import(repo, status)

    with pytest.raises(InvalidState) as exc:
        cancel_fhir_import(CancelFhirImportCommand(job_id=job_id), repo=repo)

    assert exc.value.code == "FHIR_IMPORT_NOT_CANCELLABLE"
    assert repo.fhir_imports[job_id].status == status


def test_cancel_unknown_job_raises_not_found():
    repo = FakeFhirImportRepo()

    with pytest.raises(NotFound) as exc:
        cancel_fhir_import(CancelFhirImportCommand(job_id=99), repo=repo)

    assert exc.value.code == "FHIR_IMPORT_NOT_FOUND"


@pytest.mark.parametrize("status", ["failed", "cancelled"])
def test_discard_deletes_project_files_import_and_storage_prefix(status):
    repo = FakeFhirImportRepo()
    storage = FakeStorage()
    job_id = make_planned_import(repo, status)

    result = discard_fhir_import(
        DiscardFhirImportCommand(job_id=job_id), repo=repo, storage=storage
    )

    assert result == {"status": "discarded"}
    assert repo.deleted_projects == ["my_project"]
    assert repo.fhir_imports == {}
    assert repo.files == []
    assert "my_project" not in repo.projects
    assert storage.deleted_prefixes == ["my_project"]


@pytest.mark.parametrize("status", ["planning", "importing", "done"])
def test_discard_of_active_or_finished_import_is_rejected(status):
    repo = FakeFhirImportRepo()
    storage = FakeStorage()
    job_id = make_planned_import(repo, status)

    with pytest.raises(InvalidState) as exc:
        discard_fhir_import(DiscardFhirImportCommand(job_id=job_id), repo=repo, storage=storage)

    assert exc.value.code == "FHIR_IMPORT_NOT_DISCARDABLE"
    assert repo.deleted_projects == []
    assert job_id in repo.fhir_imports
    assert len(repo.files) == 1
    assert storage.deleted_prefixes == []


def test_discard_unknown_job_reports_already_gone():
    repo = FakeFhirImportRepo()
    storage = FakeStorage()

    result = discard_fhir_import(DiscardFhirImportCommand(job_id=99), repo=repo, storage=storage)

    assert result == {"status": "already_gone"}
    assert repo.deleted_projects == []
    assert storage.deleted_prefixes == []
