from __future__ import annotations

from unittest.mock import MagicMock, patch

from google.api_core.exceptions import NotFound

from bot.gcs_sync import GcsSync


@patch("bot.gcs_sync.storage.Client")
def test_download_existing(mock_client_cls, tmp_path):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_bucket = MagicMock()
    mock_client.bucket.return_value = mock_bucket
    mock_blob = MagicMock()
    mock_bucket.blob.return_value = mock_blob

    local_path = str(tmp_path / "expenses.db")
    gcs = GcsSync("my-bucket", local_path)
    gcs.download()

    mock_blob.download_to_filename.assert_called_once_with(local_path)


@patch("bot.gcs_sync.storage.Client")
def test_download_not_found(mock_client_cls, tmp_path):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_bucket = MagicMock()
    mock_client.bucket.return_value = mock_bucket
    mock_blob = MagicMock()
    mock_bucket.blob.return_value = mock_blob
    mock_blob.download_to_filename.side_effect = NotFound("nope")

    local_path = str(tmp_path / "expenses.db")
    gcs = GcsSync("my-bucket", local_path)
    gcs.download()  # should not raise


@patch("bot.gcs_sync.storage.Client")
def test_upload(mock_client_cls, tmp_path):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_bucket = MagicMock()
    mock_client.bucket.return_value = mock_bucket
    mock_blob = MagicMock()
    mock_bucket.blob.return_value = mock_blob

    local_path = str(tmp_path / "expenses.db")
    gcs = GcsSync("my-bucket", local_path)
    gcs.upload()

    mock_blob.upload_from_filename.assert_called_once_with(local_path)
