from __future__ import annotations

import logging

from google.cloud import storage
from google.api_core.exceptions import NotFound

logger = logging.getLogger(__name__)


class GcsSync:
    """Download/upload a local SQLite file to a GCS bucket."""

    def __init__(self, bucket_name: str, local_path: str) -> None:
        self._client = storage.Client()
        self._bucket = self._client.bucket(bucket_name)
        self._blob_name = local_path.rsplit("/", 1)[-1]  # just the filename
        self._local_path = local_path

    def download(self) -> None:
        blob = self._bucket.blob(self._blob_name)
        try:
            blob.download_to_filename(self._local_path)
            logger.info("Downloaded %s from GCS", self._blob_name)
        except NotFound:
            logger.info("No existing DB in GCS, starting fresh")

    def upload(self) -> None:
        blob = self._bucket.blob(self._blob_name)
        blob.upload_from_filename(self._local_path)
        logger.info("Uploaded %s to GCS", self._blob_name)
