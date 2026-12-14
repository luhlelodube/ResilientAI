
"""Verify RabbitMQ connectivity and message delivery."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

import pika


ROOT = Path(__file__).resolve().parents[1]


def load_environment() -> dict:
    settings = {}

    for line in (ROOT / ".env").read_text(
        encoding="utf-8-sig"
    ).splitlines():

        line = line.strip()

        if not line or line.startswith("#"):
            continue

        key, value = line.split("=", 1)
        settings[key.strip()] = value.strip()

    return settings


def main() -> None:
    settings = load_environment()

    credentials = pika.PlainCredentials(
        settings["RABBITMQ_USER"],
        settings["RABBITMQ_PASSWORD"],
    )

    parameters = pika.ConnectionParameters(
        host=settings["RABBITMQ_HOST"],
        port=int(settings["RABBITMQ_PORT"]),
        virtual_host=settings["RABBITMQ_VHOST"],
        credentials=credentials,
        heartbeat=30,
        blocked_connection_timeout=30,
        connection_attempts=5,
        retry_delay=2,
    )

    connection = pika.BlockingConnection(parameters)

    try:
        channel = connection.channel()

        queue = channel.queue_declare(
            queue="",
            exclusive=True,
            auto_delete=True,
        ).method.queue

        channel.confirm_delivery()

        message_id = str(uuid.uuid4())

        payload = {
            "message_id": message_id,
            "project": "ResilientAI",
            "operation": "broker_smoke_test",
        }

        started = time.perf_counter()

        channel.basic_publish(
            exchange="",
            routing_key=queue,
            body=json.dumps(payload).encode("utf-8"),
            mandatory=True,
            properties=pika.BasicProperties(
                content_type="application/json",
                message_id=message_id,
                delivery_mode=2,
            ),
        )

        deadline = time.monotonic() + 10

        while time.monotonic() < deadline:
            method, properties, body = channel.basic_get(
                queue=queue,
                auto_ack=False,
            )

            if method is not None:
                break

            connection.sleep(0.1)

        else:
            raise TimeoutError("No message received.")

        received = json.loads(body.decode("utf-8"))

        assert received == payload
        assert properties.message_id == message_id

        channel.basic_ack(
            delivery_tag=method.delivery_tag
        )

        elapsed_ms = (
            time.perf_counter() - started
        ) * 1000

        print("RabbitMQ connection: PASS")
        print("Queue declaration: PASS")
        print("Confirmed publishing: PASS")
        print("Message consumption: PASS")
        print("Message integrity: PASS")
        print("Manual acknowledgement: PASS")
        print(f"Round-trip duration: {elapsed_ms:.3f} ms")
        print("RabbitMQ smoke test: PASS")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
