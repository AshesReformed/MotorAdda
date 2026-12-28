# Architecture and component contract

## Batch contract

The ingestor validates the inbox CSV, records malformed rows with line numbers and validation reasons, retrieves public reference data once per unique VIN/reference tuple per pass, and writes `data/raw/<batch_id>/` containing:
- `records.jsonl`: one JSON object per valid listing, including original API response text or an explicit source error/skip record.
- `invalid_rows.json`: rejected CSV rows and validation reasons.
- `manifest.json`: batch ID, timestamp, counts and status.

The ingestor inserts a pending batch row in PostgreSQL and publishes the batch ID to RabbitMQ. Raw files are on a shared Docker volume; the message carries metadata only. In scheduled mode, the inbox watcher checks the CSV hash at the configured interval and creates a new batch only when the file content changes.

## Worker contract

`WORKER_COUNT` controls the number of identical worker replicas in Docker Compose. Each worker reads the batch folder, commits the processing status, upserts vehicle/listing/recall rows, and marks the batch done before acknowledging the message. Failed processing attempts update the batch attempt count and are republished (with publisher confirms) up to the configured limit; terminal failures are routed to `batch.failed`. Unreadable or structurally invalid RabbitMQ messages are rejected without requeue and dead-lettered, preventing poison-message loops.

## Database keys and relationships

- `batches.batch_id`: primary key.
- `vehicles.vin`: unique key.
- `listings.listing_id`: primary key.
- `recalls.campaign_number`: primary key, one row per recall campaign.
- `vehicle_recalls(vehicle_id,campaign_number)`: composite primary key joining a recall campaign to every vehicle it applies to.

The join table is necessary because one campaign can cover several models/vehicles. The API reports a numeric recall count only when the lookup succeeded; unavailable recall data is returned as `null` and displayed as “Not available”. A successful lookup with an empty result is a genuine count of zero.

A failed lookup keeps the values from an earlier successful one, and a successful recall lookup replaces that vehicle's recall links. PostgreSQL `ON CONFLICT` upserts prevent duplicate records on reprocessing. Database schema initialization is protected by a transaction-scoped advisory lock so API, ingestor and worker startup cannot race through DDL changes.

## Web/API and monitoring

FastAPI reads processed listings and supports search, availability, sale-price and daily-rent filters. A WebSocket sends batch snapshots when they change. Prometheus scrapes the API and discovers all worker replicas through Docker DNS service discovery; Pushgateway receives ingestor metrics. Grafana provisions its Prometheus data source and dashboard from files.

## External API parsing

FuelEconomy.gov menu responses may encode `menuItem` as either a list or a single object. The client normalizes both shapes before matching year, make, model and vehicle options.

## Known scope constraints

Recall matches by make/model/year are model-level context, not proof that a specific VIN is affected. FuelEconomy.gov values are EPA reference estimates, not odometer readings. External vehicle reference datasets are primarily US-market-oriented.
