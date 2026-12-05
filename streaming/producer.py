import argparse
import json
import random
import time
from datetime import UTC, datetime

from confluent_kafka import Producer


def build_event(seq: int, inject_corrupt: bool = False) -> tuple[str, str]:
    order_id = f"ORD-{1000 + seq}"
    if inject_corrupt and seq % 5 == 0:
        return order_id, f'{{"order_id": "{order_id}", "unit_price": "INVALID_PRICE"}}'

    payload = {
        "order_id": order_id,
        "user_id": random.randint(1, 50),
        "product_id": random.randint(1, 20),
        "quantity": random.randint(1, 4),
        "unit_price": round(random.uniform(10.0, 250.0), 2),
        "event_timestamp": datetime.now(UTC).isoformat(),
    }
    return order_id, json.dumps(payload)


def run_producer(bootstrap_servers: str, topic: str, count: int, dry_run: bool) -> None:
    producer = None if dry_run else Producer({"bootstrap.servers": bootstrap_servers})

    for i in range(1, count + 1):
        key, value = build_event(i, inject_corrupt=True)
        if dry_run:
            print(f"[DRY-RUN] key={key} value={value}")
        else:
            producer.produce(
                topic, key=key.encode("utf-8"), value=value.encode("utf-8")
            )
            producer.poll(0)
            print(f"[SENT] topic={topic} key={key}")
            time.sleep(0.2)

    if producer:
        producer.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Checkout Event Kafka Producer")
    parser.add_argument("--broker", default="localhost:9092")
    parser.add_argument("--topic", default="checkout_events")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run_producer(args.broker, args.topic, args.count, args.dry_run)
