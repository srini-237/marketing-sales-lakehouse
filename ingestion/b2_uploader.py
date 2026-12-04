import argparse
import json
import sys
from typing import Any

import boto3

from config.settings import settings
from ingestion.api_client import fetch_entity_payload

BRONZE_ENTITIES = ("users", "products", "carts")


def get_b2_client():
    """Return an S3-compatible boto3 client configured for Backblaze B2."""
    return boto3.client(
        "s3",
        endpoint_url=settings.b2_endpoint_url,
        aws_access_key_id=settings.b2_access_key_id,
        aws_secret_access_key=settings.b2_secret_access_key,
        region_name=settings.b2_region,
    )


def build_bronze_key(entity: str, run_date: str) -> str:
    """Build Hive-style date-partitioned Bronze object key."""
    return f"bronze/{entity}/dt={run_date}/raw_{entity}.json"


def upload_bronze_json(
    payload: dict[str, Any],
    entity: str,
    run_date: str,
) -> str:
    """Serialize raw payload to UTF-8 JSON and upload directly to Backblaze B2 Bronze layer."""
    s3 = get_b2_client()
    key = build_bronze_key(entity, run_date)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    s3.put_object(
        Bucket=settings.b2_bucket_name,
        Key=key,
        Body=body,
        ContentType="application/json",
    )
    return f"b2://{settings.b2_bucket_name}/{key}"


def run_bronze_ingestion(run_date: str) -> list[str]:
    """Ingest all Bronze entities for a given run_date and stop at the storage boundary."""
    uploaded_uris: list[str] = []
    for entity in BRONZE_ENTITIES:
        payload = fetch_entity_payload(entity, run_date)
        uri = upload_bronze_json(payload, entity, run_date)
        print(
            f"[BRONZE] {entity}: {payload['metadata']['record_count']} records -> {uri}"
        )
        uploaded_uris.append(uri)
    return uploaded_uris


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Bronze layer API ingestion to Backblaze B2."
    )
    parser.add_argument(
        "--run-date", required=True, help="Logical run date (YYYY-MM-DD)"
    )
    args = parser.parse_args()

    run_bronze_ingestion(args.run_date)
    return 0


if __name__ == "__main__":
    sys.exit(main())
