# tests/smoke/test_workers_running.py
import subprocess

import pytest


@pytest.mark.parametrize("service", ["worker_prelabel", "worker_conversion", "worker_fhir"])
def test_worker_is_running(service):
    result = subprocess.run(
        ["docker", "compose", "ps", "--status", "running", "--services"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert service in result.stdout.split()
