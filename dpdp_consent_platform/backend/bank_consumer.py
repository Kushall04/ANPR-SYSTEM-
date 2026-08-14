"""Mock bank consumer: listens to RabbitMQ consent events."""
import json

import pika

from config import CONSENT_QUEUE, RABBITMQ_URL


def on_message(ch, method, properties, body):
    event = json.loads(body)
    print("\n[BANK CONSUMER] Event received:")
    print(json.dumps(event, indent=2))
    if event.get("event_type") == "CONSENT_WITHDRAWN":
        print("[BANK CONSUMER] Action -> STOP data processing for consent", event.get("consent_id"))
    else:
        print("[BANK CONSUMER] Action -> ALLOW permitted data processing")
    ch.basic_ack(delivery_tag=method.delivery_tag)


def main():
    params = pika.URLParameters(RABBITMQ_URL)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=CONSENT_QUEUE, durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=CONSENT_QUEUE, on_message_callback=on_message)
    print(f"Bank consumer listening on queue: {CONSENT_QUEUE}")
    channel.start_consuming()


if __name__ == "__main__":
    main()
