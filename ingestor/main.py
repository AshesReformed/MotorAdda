import json, os, time, logging
import pika
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
from shared.config import INVENTORY_PATH, RAW_BATCH_DIR, ENABLE_EXTERNAL_APIS, RABBITMQ_URL, PUSHGATEWAY_URL
from shared.db import connect, init_db
from ingestor.csv_reader import read_inventory
from ingestor.staging import create_batch
from ingestor.api_client import safe_fetch, fetch_vpic, fetch_recalls, fetch_fuel_economy

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def publish_batch(batch_id):
    params = pika.URLParameters(RABBITMQ_URL)
    params.heartbeat = 30
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        channel.exchange_declare(exchange="motoradda.events", exchange_type="direct", durable=True)
        channel.queue_declare(queue="batch.process", durable=True, arguments={"x-dead-letter-exchange": "motoradda.dlx", "x-dead-letter-routing-key": "batch.failed"})
        channel.exchange_declare(exchange="motoradda.dlx", exchange_type="direct", durable=True)
        channel.queue_declare(queue="batch.failed", durable=True)
        channel.queue_bind(queue="batch.process", exchange="motoradda.events", routing_key="batch.ready")
        channel.basic_publish(exchange="motoradda.events", routing_key="batch.ready", body=json.dumps({"batch_id": batch_id}), properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"))
    finally:
        connection.close()

def run_once():
    init_db()
    rows, invalid = read_inventory(INVENTORY_PATH)
    api_records = []
    for row in rows:
        if ENABLE_EXTERNAL_APIS:
            vpic = safe_fetch(fetch_vpic, row["VIN"], row["model_year"])
            recalls = safe_fetch(fetch_recalls, row["make"], row["model"], row["model_year"])
            fuel = safe_fetch(fetch_fuel_economy, row["make"], row["model"], row["model_year"])
        else:
            vpic = recalls = fuel = {"ok": False, "raw": None, "data": None, "error": "External API calls disabled by configuration"}
        api_records.append({"listing": row, "vpic": vpic, "recalls": recalls, "fuel_economy": fuel})
    batch_id, folder = create_batch(RAW_BATCH_DIR, rows, invalid, api_records)
    with connect() as conn:
        conn.execute("INSERT INTO batches(batch_id,status,record_count) VALUES (%s,'pending',%s)", (batch_id, len(rows)))
        conn.commit()
    publish_batch(batch_id)
    try:
        registry = CollectorRegistry()
        g = Gauge("motoradda_ingestor_batches_total", "Batches collected by ingestor", registry=registry)
        g.set(1)
        push_to_gateway(PUSHGATEWAY_URL, job="motoradda_ingestor", registry=registry)
    except Exception as exc:
        logging.warning("Pushgateway metrics unavailable: %s", exc)
    logging.info("Created and published batch %s (%s listings, %s invalid rows) at %s", batch_id, len(rows), len(invalid), folder)
    return batch_id

if __name__ == "__main__":
    run_once()
    if os.getenv("RUN_ONCE", "true").lower() != "true":
        while True:
            time.sleep(int(os.getenv("INGEST_INTERVAL_SECONDS", "300")))
            try: run_once()
            except Exception: logging.exception("Scheduled ingestion failed")
