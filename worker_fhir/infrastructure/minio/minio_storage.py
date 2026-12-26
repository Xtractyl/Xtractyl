# worker_fhir/infrastructure/minio/minio_storage.py
from __future__ import annotations

import io
import os

import urllib3
from domain.errors import ExternalServiceError
from infrastructure.interfaces.storage import StorageInterface

from minio import Minio
from minio.error import MinioException

MINIO_ENDPOINT = (
    os.getenv("MINIO_CONTAINER_NAME", "minio") + ":" + os.getenv("MINIO_API_PORT", "9000")
)
MINIO_ACCESS_KEY = os.getenv("MINIO_ROOT_USER", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_ROOT_PASSWORD", "yourpassword")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "xtractyl")


class MinioStorage(StorageInterface):
    def __init__(
        self,
        endpoint: str = MINIO_ENDPOINT,
        access_key: str = MINIO_ACCESS_KEY,
        secret_key: str = MINIO_SECRET_KEY,
        bucket: str = MINIO_BUCKET,
    ):
        self._client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)
        self._bucket = bucket

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        try:
            self._client.put_object(
                self._bucket, key, io.BytesIO(data), length=len(data), content_type=content_type
            )
        except (MinioException, urllib3.exceptions.HTTPError) as e:
            raise ExternalServiceError(
                code="MINIO_PUT_FAILED",
                message=f"Could not write {key} to MinIO.",
                meta={"key": key, "error": str(e)},
            ) from e
