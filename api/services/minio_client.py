from collections.abc import Iterator
from functools import lru_cache

from fastapi import UploadFile
from minio import Minio

from api.utils.settings import get_settings


class MinioClient:
        def __init__(self):
            settings = get_settings()
            self.client = Minio(
                settings.minio_endpoint,
                access_key=settings.minio_user,
                secret_key=settings.minio_secret,
            )

        def upload_file(self, file: UploadFile, bucket_name: str):
            bucket_exists = self.client.bucket_exists(bucket_name)
            if not bucket_exists:
                self.client.make_bucket(bucket_name)
                print(f'Creating bucket named {bucket_name}.')
            else:
                print(f'Bucket named {bucket_name} already exists.')

            result = self.client.put_object(bucket_name, file.filename, file.file, file.size)
            return result

        # def download_file(self, bucket_name: str, file_name: str):
        #     result = self.client.get_object(bucket_name, file_name)
        #     return result

        def stream_object(
            self,
            bucket_name: str,
            object_name: str,
        ) -> Iterator[bytes]:
            response = None

            try:
                response = self.client.get_object(bucket_name, object_name)

                yield from response.stream(32 * 1024)
            finally:
                if response is not None:
                    response.close()
                    response.release_conn()

@lru_cache
def get_minio_client() -> MinioClient:
    return MinioClient()