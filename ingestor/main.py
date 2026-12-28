import hashlib, json, os, time, logging
from pathlib import Path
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

def enrich_rows(rows):
    """Fetch each unique vehicle/reference tuple once per ingestion batch."""
    vpic_cache, recall_cache, fuel_cache = {}, {}, {}
    api_records = []
    skipped = {"ok": False, "raw": None, "data": None, "error": "External API calls disabled by configuration"}
    for row in rows:
        if not ENABLE_EXTERNAL_APIS:
            vpic = recalls = fuel = skipped
        else:
            vin_key = row["VIN"]
            ref_key = (row["make"].casefold(), row["model"].casefold(), int(row["model_year"]))
            if vin_key not in vpic_cache:
                vpic_cache[vin_key] = safe_fetch(fetch_vpic, vin_key, row["model_year"])
            if ref_key not in recall_cache:
                recall_cache[ref_key] = safe_fetch(fetch_recalls, row["make"], row["model"], row["model_year"])
            if ref_key not in fuel_cache:
                fuel_cache[ref_key] = safe_fetch(fetch_fuel_economy, row["make"], row["model"], row["model_year"])
            vpic, recalls, fuel = vpic_cache[vin_key], recall_cache[ref_key], fuel_cache[ref_key]
        api_records.append({"listing": row, "vpic": vpic, "recalls": recalls, "fuel_economy": fuel})
    return api_records

def run_once():
    init_db()
    rows, invalid = read_inventory(INVENTORY_PATH)
    api_records = enrich_rows(rows)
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

def inventory_signature(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

if __name__ == "__main__":
    run_once()
    if os.getenv("RUN_ONCE", "false").lower() != "true":
        interval = max(10, int(os.getenv("INGEST_INTERVAL_SECONDS", "300")))
        last_signature = inventory_signature(INVENTORY_PATH)
        logging.info("Scheduled inbox watcher active; checking every %s seconds", interval)
        while True:
            time.sleep(interval)
            try:
                current_signature = inventory_signature(INVENTORY_PATH)
                if current_signature != last_signature:
                    run_once()
                    last_signature = current_signature
                    logging.info("Inventory change detected and ingested")
            except Exception:
                logging.exception("Scheduled inbox check/ingestion failed; will retry")
