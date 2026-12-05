import argparse
import json
import os
import shutil
from datetime import UTC, datetime, timedelta

import pyspark
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, current_timestamp, from_json, lit, window
from pyspark.sql.functions import round as _round
from pyspark.sql.functions import sum as _sum
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

CHECKOUT_SCHEMA = StructType(
    [
        StructField("order_id", StringType(), False),
        StructField("user_id", IntegerType(), False),
        StructField("product_id", IntegerType(), False),
        StructField("quantity", IntegerType(), False),
        StructField("unit_price", DoubleType(), False),
        StructField("event_timestamp", TimestampType(), False),
    ]
)


def get_spark(
    app_name: str = "CheckoutStreamProcessor", with_kafka: bool = False
) -> SparkSession:
    builder = (
        SparkSession.builder.master("local[2]")
        .appName(app_name)
        .config("spark.sql.shuffle.partitions", "2")
    )
    if with_kafka:
        ver = pyspark.__version__
        builder = builder.config(
            "spark.jars.packages", f"org.apache.spark:spark-sql-kafka-0-10_2.13:{ver}"
        )
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def process_stream(raw_df):
    parsed_df = raw_df.withColumn(
        "parsed", from_json(col("raw_value"), CHECKOUT_SCHEMA)
    )

    is_corrupt = (
        col("parsed").isNull()
        | col("parsed.order_id").isNull()
        | col("parsed.unit_price").isNull()
        | (col("parsed.unit_price") <= 0)
    )

    dlq_df = parsed_df.filter(is_corrupt).select(
        col("raw_value").alias("corrupt_payload"),
        lit("SCHEMA_OR_VALIDATION_ERROR").alias("dlq_reason"),
        current_timestamp().alias("quarantined_at"),
    )

    valid_df = (
        parsed_df.filter(~is_corrupt)
        .select("parsed.*")
        .withColumn("revenue", col("quantity") * col("unit_price"))
        .withWatermark("event_timestamp", "10 minutes")
        .groupBy(window(col("event_timestamp"), "5 minutes"))
        .agg(
            count("order_id").alias("order_count"),
            _round(_sum("revenue"), 2).alias("total_revenue"),
        )
        .select(
            col("window.start").alias("window_start"),
            col("window.end").alias("window_end"),
            col("order_count"),
            col("total_revenue"),
        )
    )
    return valid_df, dlq_df


def run_local_test() -> None:
    from producer import build_event

    base_dir = "data/streaming_test"
    shutil.rmtree(base_dir, ignore_errors=True)
    os.makedirs(f"{base_dir}/input", exist_ok=True)

    with open(f"{base_dir}/input/batch_1.jsonl", "w") as f:
        for i in range(1, 11):
            _, val = build_event(i, inject_corrupt=True)
            f.write(val + "\n")

    future_ts = (datetime.now(UTC) + timedelta(minutes=16)).isoformat()
    watermark_event = json.dumps(
        {
            "order_id": "ORD-9999",
            "user_id": 1,
            "product_id": 1,
            "quantity": 1,
            "unit_price": 10.0,
            "event_timestamp": future_ts,
        }
    )
    with open(f"{base_dir}/input/batch_2.jsonl", "w") as f:
        f.write(watermark_event + "\n")

    spark = get_spark()
    raw_stream = (
        spark.readStream.option("maxFilesPerTrigger", 1)
        .text(f"{base_dir}/input")
        .withColumnRenamed("value", "raw_value")
    )
    valid_df, dlq_df = process_stream(raw_stream)

    q_valid = (
        valid_df.writeStream.outputMode("append")
        .format("parquet")
        .option("path", f"{base_dir}/gold_windows")
        .option("checkpointLocation", f"{base_dir}/chk_valid")
        .trigger(availableNow=True)
        .start()
    )
    q_dlq = (
        dlq_df.writeStream.outputMode("append")
        .format("json")
        .option("path", f"{base_dir}/dlq")
        .option("checkpointLocation", f"{base_dir}/chk_dlq")
        .trigger(availableNow=True)
        .start()
    )
    q_valid.awaitTermination()
    q_dlq.awaitTermination()

    print("=== GOLD 5-MIN WINDOW AGGREGATES ===")
    spark.read.parquet(f"{base_dir}/gold_windows").show(truncate=False)
    print("=== DEAD LETTER QUEUE (QUARANTINED EVENTS) ===")
    spark.read.json(f"{base_dir}/dlq").show(truncate=False)


def run_kafka_stream(broker: str, topic: str) -> None:
    spark = get_spark(with_kafka=True)
    kafka_df = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", broker)
        .option("subscribe", topic)
        .option("startingOffsets", "earliest")
        .load()
        .select(col("value").cast("string").alias("raw_value"))
    )
    valid_df, dlq_df = process_stream(kafka_df)
    q_valid = valid_df.writeStream.outputMode("append").format("console").start()
    q_dlq = dlq_df.writeStream.outputMode("append").format("console").start()
    q_valid.awaitTermination()
    q_dlq.awaitTermination()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["test", "kafka"], default="test")
    parser.add_argument("--broker", default="localhost:9092")
    parser.add_argument("--topic", default="checkout_events")
    args = parser.parse_args()
    if args.mode == "test":
        run_local_test()
    else:
        run_kafka_stream(args.broker, args.topic)
