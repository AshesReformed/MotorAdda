# Short viva preparation

**What is MotorAdda?** An academic prototype that compares sample vehicle listing prices and rental rates while demonstrating a data pipeline.

**Why RabbitMQ?** It decouples collection from processing. The ingestor can finish creating a raw batch without waiting for a worker.

**Why send only a batch ID?** Batch files are stored on a shared Docker volume. The message stays small and workers retrieve the batch by ID.

**What is idempotency?** Repeating a batch should not create duplicate records. Primary/unique keys and PostgreSQL upserts enforce this for listings, VINs and recall campaigns.

**Why is there a vehicle_recalls table?** One recall campaign can apply to several vehicles. The `recalls` table stores each campaign once, while `vehicle_recalls` links that campaign to every matching vehicle. Its two columns form a composite primary key, preventing duplicate links.

**How are recall counts displayed?** If the lookup succeeds and returns no campaigns, the count is 0. If the lookup fails or is unavailable, the count is NULL and the dashboard says “Not available”. A make/model/year match is not proof that an individual VIN is affected.

**How is fault tolerance shown?** Failed processing attempts are retried up to three attempts and then routed to a dead-letter queue. Unreadable messages are rejected without requeue so they cannot loop forever. A worker acknowledges a valid message only after database processing succeeds.

**How is scaling shown?** Multiple identical worker containers can consume the durable RabbitMQ queue concurrently. `WORKER_COUNT` controls the replica count, and Prometheus discovers worker replicas through Docker DNS.

**What does MPG mean here?** EPA combined fuel economy is a reference estimate. It is not odometer mileage and may not match a Pakistan-market variant.

**What does break-even days mean?** Sale price divided by daily rental rate, rounded up. It compares listed price only and excludes other ownership costs.

**What happens if an API is unavailable?** The raw batch stores an error status for that source and the listing can still be processed with missing reference fields.

**What happens if a CSV row is incomplete?** The row is skipped, its line number and validation reasons are stored in the invalid-row report, and later rows continue to be processed.

**Why use a sample CSV?** The proposal defines a team-prepared sample inventory and excludes scraping dealership sites or claiming real-time stock.

**What if an API fails when a vehicle is processed again?** The upsert keeps the earlier values with `COALESCE`, so an outage does not erase good data.

**Why publisher confirms?** The worker acknowledges the original message only after RabbitMQ confirms the retry or dead-letter copy, so a batch is not silently lost.

**What has been tested?** State the exact tests run. The GitHub Actions workflow builds the application image and runs the offline pytest suite inside that container. Docker Compose with live PostgreSQL/RabbitMQ, multi-worker monitoring and live public API checks still require a separate Docker/network runtime; do not claim they passed unless actually run.
