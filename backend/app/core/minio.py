import io
import os

from minio import Minio

from app.config import settings


class StorageClient:
    def __init__(self):
        self.client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=False,
        )
        self.bucket = "session-uploads"

    def ensure_bucket(self):
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    async def upload_file(self, session_id: str, file_id: str, file_data: bytes):
        self.ensure_bucket()
        self.client.put_object(
            self.bucket,
            f"{session_id}/{file_id}",
            io.BytesIO(file_data),
            len(file_data),
        )

    async def get_file(self, session_id: str, file_id: str) -> bytes:
        response = self.client.get_object(self.bucket, f"{session_id}/{file_id}")
        data = response.read()
        response.close()
        return data

    async def delete_session_files(self, session_id: str):
        objects = self.client.list_objects(self.bucket, prefix=f"{session_id}/")
        for obj in objects:
            self.client.remove_object(self.bucket, obj.object_name)

    async def delete_file(self, session_id: str, file_id: str):
        self.client.remove_object(self.bucket, f"{session_id}/{file_id}")


storage = StorageClient()
