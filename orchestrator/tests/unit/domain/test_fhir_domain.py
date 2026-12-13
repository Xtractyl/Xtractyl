# orchestrator/tests/unit/domain/test_fhir_domain.py
from datetime import date

import pytest
from db.models import FhirImport
from domain.errors import AlreadyExists, ExternalServiceError, NotFound
from domain.fhir import get_fhir_import_status, start_fhir_bundle_import
from domain.models.fhir import FhirImportStatusCommand, StartFhirBundleImportCommand

from tests.unit.fakes.fhir_import_repository import FakeFhirImportRepo
from tests.unit.fakes.queue import FakeFhirBundleImportQueue


def make_cmd(**overrides):
    values = {
        "project": "my_project",
        "date_from": date(2018, 1, 1),
        "date_to": date(2018, 12, 31),
        "max_sample_size": 50,
        "min_sample_size": 10,
    }
    values.update(overrides)
    return StartFhirBundleImportCommand(**values)


def test_start_creates_project_import_row_and_queues_job():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue()

    result = start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue)

    assert result == {"job_id": 1, "status": "planning"}
    assert repo.projects["my_project"].source == "fhir_html"
    row = repo.fhir_imports[1]
    assert row.project == "my_project"
    assert (row.date_from, row.date_to) == (date(2018, 1, 1), date(2018, 12, 31))
    assert (row.max_sample_size, row.min_sample_size) == (50, 10)
    assert row.status == "planning"
    assert queue.pushed == [
        {
            "job_id": 1,
            "project": "my_project",
            "date_from": "2018-01-01",
            "date_to": "2018-12-31",
            "max_sample_size": 50,
            "min_sample_size": 10,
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

    start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue)

    assert commits_at_push == [1]


def test_start_rejects_existing_project():
    repo = FakeFhirImportRepo(existing_projects={"my_project"})
    queue = FakeFhirBundleImportQueue()

    with pytest.raises(AlreadyExists):
        start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue)

    assert repo.fhir_imports == {}
    assert queue.pushed == []


def test_start_removes_project_again_when_queueing_fails():
    repo = FakeFhirImportRepo()
    queue = FakeFhirBundleImportQueue(fail=True)

    with pytest.raises(ExternalServiceError):
        start_fhir_bundle_import(make_cmd(), repo=repo, queue=queue)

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
        "total_files": 50,
        "imported_files": 12,
        "candidates_found": 312,
        "error": None,
    }


def test_status_of_job_still_planning_has_no_total_yet():
    repo = FakeFhirImportRepo()
    job_id = repo.create_fhir_import("my_project", date(2018, 1, 1), date(2018, 1, 31), 10, 1)

    result = get_fhir_import_status(FhirImportStatusCommand(job_id=job_id), repo=repo)

    assert result["status"] == "planning"
    assert result["total_files"] is None
    assert result["candidates_found"] is None


def test_status_unknown_job_raises_not_found():
    repo = FakeFhirImportRepo()

    with pytest.raises(NotFound) as exc:
        get_fhir_import_status(FhirImportStatusCommand(job_id=99), repo=repo)

    assert exc.value.code == "FHIR_IMPORT_NOT_FOUND"
