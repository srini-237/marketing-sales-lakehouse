import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streaming"))
from stream_processor import get_spark, process_stream


def test_stream_window_and_dlq(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    base_ts = datetime(2026, 12, 5, 11, 1, 0, tzinfo=UTC)
    batch_1 = [
        json.dumps(
            {
                "order_id": "ORD-1",
                "user_id": 1,
                "product_id": 10,
                "quantity": 2,
                "unit_price": 50.0,
                "event_timestamp": base_ts.isoformat(),
            }
        ),
        json.dumps(
            {
                "order_id": "ORD-2",
                "user_id": 2,
                "product_id": 11,
                "quantity": 1,
                "unit_price": 49.99,
                "event_timestamp": (base_ts + timedelta(minutes=1)).isoformat(),
            }
        ),
        '{"order_id": "ORD-BAD", "unit_price": "CORRUPT"}',
    ]
    (input_dir / "batch_1.jsonl").write_text("\n".join(batch_1) + "\n")

    watermark_event = json.dumps(
        {
            "order_id": "ORD-WM",
            "user_id": 3,
            "product_id": 12,
            "quantity": 1,
            "unit_price": 10.0,
            "event_timestamp": (base_ts + timedelta(minutes=20)).isoformat(),
        }
    )
    (input_dir / "batch_2.jsonl").write_text(watermark_event + "\n")

    spark = get_spark("TestCheckoutStream")
    raw = (
        spark.readStream.option("maxFilesPerTrigger", 1)
        .text(str(input_dir))
        .withColumnRenamed("value", "raw_value")
    )
    valid_df, dlq_df = process_stream(raw)

    q1 = (
        valid_df.writeStream.outputMode("append")
        .format("parquet")
        .option("path", str(tmp_path / "gold"))
        .option("checkpointLocation", str(tmp_path / "chk1"))
        .trigger(availableNow=True)
        .start()
    )
    q2 = (
        dlq_df.writeStream.outputMode("append")
        .format("json")
        .option("path", str(tmp_path / "dlq"))
        .option("checkpointLocation", str(tmp_path / "chk2"))
        .trigger(availableNow=True)
        .start()
    )
    q1.awaitTermination()
    q2.awaitTermination()

    gold_rows = spark.read.parquet(str(tmp_path / "gold")).collect()
    dlq_rows = spark.read.json(str(tmp_path / "dlq")).collect()

    assert len(gold_rows) == 1
    assert gold_rows[0]["order_count"] == 2
    assert gold_rows[0]["total_revenue"] == 149.99
    assert len(dlq_rows) == 1
