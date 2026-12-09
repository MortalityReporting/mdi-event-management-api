from collections.abc import Iterator
from functools import lru_cache

from fastapi import UploadFile
from minio import Minio

from api.utils.settings import get_settings


class MinioClient:
        def __init__(self):
            settings = get_settings()
            self.event_bucket = settings.minio_bucket
            self.client = Minio(
                settings.minio_endpoint,
                access_key=settings.minio_user,
                secret_key=settings.minio_secret,
            )

        def upload_file(self, file: UploadFile, user_id: str, event_id: str, test_id: str):
            bucket_exists = self.client.bucket_exists(self.event_bucket)
            if not bucket_exists:
                self.client.make_bucket(self.event_bucket)
                print(f'Creating bucket named {self.event_bucket}.')
            else:
                print(f'Bucket named {self.event_bucket} already exists.')
            length = file.size if file.size is not None else -1

            file_name = f"{user_id}/{event_id}/{test_id}.zip"
            result = self.client.put_object(
                self.event_bucket,
                file_name,
                file.file,
                length, part_size=10 * 1024 * 1024,)
            return result

        # def download_file(self, bucket_name: str, file_name: str):
        #     result = self.client.get_object(bucket_name, file_name)
        #     return result

        def stream_object(
            self,
            user_id: str,
            event_id: str,
            test_id: str
        ) -> Iterator[bytes]:
            response = None
            file_name = f"{user_id}/{event_id}/{test_id}.zip"

            try:
                response = self.client.get_object(self.event_bucket, file_name)

                yield from response.stream(32 * 1024)
            finally:
                if response is not None:
                    response.close()
                    response.release_conn()

@lru_cache
def get_minio_client() -> MinioClient:
    return MinioClient()