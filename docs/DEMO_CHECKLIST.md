# MotorAdda demo checklist

1. Show the sample inventory CSV and explain that it is manually prepared sample data.
2. Start services with `docker compose up --build -d`.
3. Show a timestamped directory under `data/raw/` containing `records.jsonl`, `invalid_rows.json`, and `manifest.json`.
4. Show the matching batch row in PostgreSQL and the RabbitMQ `batch.process` queue.
5. Show worker logs confirming successful processing.
6. Open the dashboard, search listings, open a listing and change the rental period.
7. Show `/api/batches` and the WebSocket activity panel.
8. Open Prometheus and Grafana to show metrics.
9. Explain scaling with `docker compose up -d --scale worker=3`.
10. Explain idempotency: reprocessing uses database upserts and unique constraints.

Do not claim live APIs matched the sample vehicles unless raw batch responses confirm it. Default offline mode is intended for a deterministic classroom demonstration.
