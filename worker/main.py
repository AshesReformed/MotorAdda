import json, logging, time
import pika
from prometheus_client import Counter, start_http_server
from shared.config import RABBITMQ_URL, RAW_BATCH_DIR, MAX_DELIVERY_ATTEMPTS, WORKER_PREFETCH
from shared.db import init_db, connect
from worker.processor import process_batch

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
PROCESSED = Counter("motoradda_worker_batches_processed_total", "Successfully processed batches")
FAILED = Counter("motoradda_worker_batches_failed_total", "Failed batch attempts")
INVALID = Counter("motoradda_worker_messages_invalid_total", "Malformed messages sent to dead-letter queue")

def main():
    init_db()
    start_http_server(9101)
    while True:
        connection = None
        try:
            connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
            channel = connection.channel()
            channel.confirm_delivery()
            channel.basic_qos(prefetch_count=WORKER_PREFETCH)
            channel.exchange_declare(exchange="motoradda.events", exchange_type="direct", durable=True)
            channel.exchange_declare(exchange="motoradda.dlx", exchange_type="direct", durable=True)
            channel.queue_declare(queue="batch.failed", durable=True)
            channel.queue_bind(queue="batch.failed", exchange="motoradda.dlx", routing_key="batch.failed")
            channel.queue_declare(queue="batch.process", durable=True, arguments={"x-dead-letter-exchange":"motoradda.dlx","x-dead-letter-routing-key":"batch.failed"})
            channel.queue_bind(queue="batch.process", exchange="motoradda.events", routing_key="batch.ready")
            def callback(ch, method, properties, body):
                try:
                    payload = json.loads(body)
                    batch_id = payload["batch_id"]
                    if not isinstance(batch_id, str) or not batch_id.strip():
                        raise ValueError("batch_id must be a non-empty string")
                except (json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError, ValueError) as exc:
                    INVALID.inc()
                    logging.error("Rejecting malformed RabbitMQ message: %s", exc)
                    ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
                    return

                attempts = int((properties.headers or {}).get("x-attempts", 0))
                next_attempt = attempts + 1
                try:
                    process_batch(batch_id, RAW_BATCH_DIR)
                    PROCESSED.inc()
                    ch.basic_ack(method.delivery_tag)
                    logging.info("Processed batch %s", batch_id)
                except Exception as exc:
                    FAILED.inc()
                    logging.exception("Batch %s failed on attempt %s", batch_id, next_attempt)
                    terminal = next_attempt >= MAX_DELIVERY_ATTEMPTS
                    with connect() as conn:
                        status = "failed" if terminal else "pending"
                        conn.execute("UPDATE batches SET status=%s,attempts=GREATEST(attempts,%s),error=%s,updated_at=NOW() WHERE batch_id=%s",
                                     (status, next_attempt, str(exc)[:1000], batch_id))
                        conn.commit()
                    if terminal:
                        ch.basic_publish(exchange="motoradda.dlx", routing_key="batch.failed", body=body,
                                         properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"))
                    else:
                        ch.basic_publish(exchange="motoradda.events", routing_key="batch.ready", body=body,
                                         properties=pika.BasicProperties(delivery_mode=2, content_type="application/json",
                                                                         headers={"x-attempts": next_attempt}))
                    ch.basic_ack(method.delivery_tag)
            channel.basic_consume(queue="batch.process", on_message_callback=callback)
            logging.info("Worker ready; waiting for batches")
            channel.start_consuming()
        except Exception:
            logging.exception("Worker connection loop failed; retrying")
            time.sleep(5)
        finally:
            try:
                if connection and connection.is_open:
                    connection.close()
            except Exception:
                pass

if __name__ == "__main__":
    main()
