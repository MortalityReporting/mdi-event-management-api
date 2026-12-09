from io import BytesIO
from unittest.mock import Mock

from fastapi import UploadFile

from api.services.minio_client import MinioClient


class FakeObjectResponse:
    def __init__(self, chunks=None, error=None):
        self.chunks = chunks or []
        self.error = error
        self.closed = False
        self.released = False

    def stream(self, _chunk_size):
        for chunk in self.chunks:
            if self.error is not None:
                raise self.error
            yield chunk

    def close(self):
        self.closed = True

    def release_conn(self):
        self.released = True


def client_with_mocked_minio():
    client = MinioClient()
    client.client = Mock()
    return client


def test_stream_object_yields_chunks_and_releases_response():
    client = client_with_mocked_minio()
    response = FakeObjectResponse([b"first", b"second"])
    client.client.get_object.return_value = response

    chunks = list(client.stream_object("user-1", "event-1", "test-1"))

    assert chunks == [b"first", b"second"]
    assert response.closed is True
    assert response.released is True
    client.client.get_object.assert_called_once_with(
        "attachments",
        "user-1/event-1/test-1.zip",
    )


def test_stream_object_releases_response_when_streaming_fails():
    client = client_with_mocked_minio()
    response = FakeObjectResponse([b"first"], RuntimeError("stream failed"))
    client.client.get_object.return_value = response

    try:
        list(client.stream_object("user-1", "event-1", "test-1"))
    except RuntimeError as error:
        assert str(error) == "stream failed"
    else:
        raise AssertionError("Expected streaming to fail")

    assert response.closed is True
    assert response.released is True


def test_upload_file_creates_missing_bucket_and_uploads_file():
    client = client_with_mocked_minio()
    client.client.bucket_exists.return_value = False
    upload = UploadFile(filename="document.pdf", file=BytesIO(b"content"))
    upload.size = 7

    result = client.upload_file(upload, "user-1", "event-1", "test-1")

    client.client.make_bucket.assert_called_once_with("attachments")
    client.client.put_object.assert_called_once_with(
        "attachments",
        "user-1/event-1/test-1.zip",
        upload.file,
        7,
        part_size=10 * 1024 * 1024,
    )
    assert result == client.client.put_object.return_value


def test_upload_file_uses_unknown_length_for_missing_file_size():
    client = client_with_mocked_minio()
    client.client.bucket_exists.return_value = True
    upload = UploadFile(filename="document.pdf", file=BytesIO(b"content"))
    upload.size = None

    client.upload_file(upload, "user-1", "event-1", "test-1")

    client.client.put_object.assert_called_once_with(
        "attachments",
        "user-1/event-1/test-1.zip",
        upload.file,
        -1,
        part_size=10 * 1024 * 1024,
    )


def test_upload_file_does_not_create_existing_bucket():
    client = client_with_mocked_minio()
    client.client.bucket_exists.return_value = True
    upload = UploadFile(filename="document.pdf", file=BytesIO(b"content"))

    client.upload_file(upload, "user-1", "event-1", "test-1")

    client.client.make_bucket.assert_not_called()
