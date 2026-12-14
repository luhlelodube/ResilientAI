"""Phase 3 broker configuration and message encoding."""
import json
import os
import pika

EXCHANGE = 'resilientai.tasks.v1'
RESULT_QUEUE = 'resilientai.results.v1'
MAX_IMAGE_BYTES = 20 * 1024 * 1024

def connect():
    return pika.BlockingConnection(pika.ConnectionParameters(
        host=os.getenv('RABBITMQ_HOST', 'localhost'),
        port=int(os.getenv('RABBITMQ_PORT', '5672')),
        virtual_host=os.getenv('RABBITMQ_VHOST', 'resilientai'),
        credentials=pika.PlainCredentials(os.environ['RABBITMQ_USER'], os.environ['RABBITMQ_PASSWORD']),
        heartbeat=60, blocked_connection_timeout=10, socket_timeout=5,
        connection_attempts=3, retry_delay=1))

def setup(ch):
    ch.exchange_declare(exchange=EXCHANGE, exchange_type='direct', durable=True)
    ch.queue_declare(queue=RESULT_QUEUE, durable=True)

def encode(value):
    return json.dumps(value, allow_nan=False, separators=(',', ':')).encode('utf-8')

def publish(ch, exchange, key, payload):
    ch.basic_publish(exchange=exchange, routing_key=key, body=encode(payload), mandatory=True,
        properties=pika.BasicProperties(content_type='application/json', delivery_mode=2,
            message_id=payload['task_id'], correlation_id=payload['attempt_id']))
