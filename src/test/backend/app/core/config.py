import os
from dotenv import load_dotenv

load_dotenv("src/test/backend/app/.env")

class Setting:
    POSTGRESQL= os.getenv("POSTGRESQL")
    SECRET_KEY= os.getenv("SECRET_KEY")
    ALGORITHM= os.getenv("ALGORITHM")
    ACCESS_TOKEN_EXPIRED_MINUTES= int (os.getenv("ACCESS_TOKEN_EXPIRED_MINUTES", 15))
    REFRESH_TOKEN_EXPRED_DAYS=int (os.getenv("REFRESH_TOKEN_EXPRED_DAYS", 7))
    S3_ENDPOINT_URL=os.getenv("S3_ENDPOINT_URL")
    S3_ACCESS_KEY=os.getenv("S3_ACCESS_KEY")
    S3_SECRET_KEY=os.getenv("S3_SECRET_KEY")
    S3_BUCKET_NAME=os.getenv("S3_BUCKET_NAME")

setting = Setting()