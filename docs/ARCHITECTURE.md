# Architecture and component contract

## Batch contract

The ingestor creates `data/raw/<batch_id>/` with `records.jsonl` (one JSON object per valid listing), `invalid_rows.json` (rejected CSV rows and reasons), and `manifest.json` (batch ID, timestamp, counts and status). It inserts a batch row as pending and publishes a batch ID to RabbitMQ. Raw files are on a shared Docker volume; the message carries metadata only.

## Worker contract

A worker reads the batch folder, marks the batch processing, upserts vehicle/listing/recall rows, then marks the batch done and acknowledges the message. Failures are republished with an incremented attempt header; after three attempts they are routed to `batch.failed`.

## Database keys

- `batches.batch_id`: primary key.
- `vehicles.vin`: unique key.
- `listings.listing_id`: primary key.
- `recalls.campaign_number`: primary key.

PostgreSQL `ON CONFLICT` upserts prevent duplicate records on reprocessing.

## Web/API and monitoring

FastAPI reads processed listings. A WebSocket sends batch snapshots when they change. Prometheus scrapes API and worker metrics and Pushgateway receives ingestor metrics. Grafana provisions a Prometheus data source and dashboard from files.
