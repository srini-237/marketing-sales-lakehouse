import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    b2_region: str = os.getenv("B2_REGION", "")
    b2_endpoint_url: str = os.getenv("B2_ENDPOINT_URL", "")
    b2_access_key_id: str = os.getenv("B2_ACCESS_KEY_ID", "")
    b2_secret_access_key: str = os.getenv("B2_SECRET_ACCESS_KEY", "")
    b2_bucket_name: str = os.getenv("B2_BUCKET_NAME", "")
    duckdb_path: str = os.getenv("DUCKDB_PATH", "data/warehouse/marketing_dw.duckdb")
    api_base_url: str = os.getenv("API_BASE_URL", "https://dummyjson.com")
    rate_limit_delay_sec: float = float(os.getenv("RATE_LIMIT_DELAY_SEC", "0.5"))
    synthetic_user_count: int = int(os.getenv("SYNTHETIC_USER_COUNT", "2500"))
    inactive_user_ratio: float = float(os.getenv("INACTIVE_USER_RATIO", "0.10"))
    daily_target_records: int = int(os.getenv("DAILY_TARGET_RECORDS", "5000"))


settings = Settings()
