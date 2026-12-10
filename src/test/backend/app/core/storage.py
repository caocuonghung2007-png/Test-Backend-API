import boto3
from botocore.config import Config

from test.backend.app.core.config import setting

s3_client = boto3.client(
    "s3",
    endpoint_url=setting.S3_ENDPOINT_URL,
    aws_access_key_id=setting.S3_ACCESS_KEY,
    aws_secret_access_key=setting.S3_SECRET_KEY,
    config=Config(signature_version="s3v4"),
    region_name="auto",
)
BUCKET_NAME = setting.S3_BUCKET_NAME

def create_presigned_upload_url(storage_key: str, content_type: str, expires_in: int = 300) -> str:
    return s3_client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": BUCKET_NAME,
            "Key": storage_key,
            "ContentType": content_type,
        },
        ExpiresIn=expires_in
    )

def inspect_uploaded_object(storage_key: str) -> tuple[int, bytes]:
    head = s3_client.head_object(Bucket=BUCKET_NAME, Key=storage_key)
    actual_size = head["ContentLength"]
    obj = s3_client.get_object(Bucket=BUCKET_NAME, Key=storage_key, Range="bytes=0-2047")
    header_bytes = obj["Body"].read()
    return actual_size, header_bytes

def delete_from_storage(storage_key: str):
    s3_client.delete_object(Bucket=BUCKET_NAME, Key=storage_key)

def create_presigned_view_url(storage_key: str, expires_in: int = 900) -> str:
    return s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": BUCKET_NAME,
            "Key": storage_key,
            "ResponseContentDisposition": "inline"
        },
        ExpiresIn=expires_in
    )