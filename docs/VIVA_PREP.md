# Short viva preparation

**What is MotorAdda?** An academic prototype that compares sample vehicle listing prices and rental rates while demonstrating a data pipeline.

**Why RabbitMQ?** It decouples collection from processing. The ingestor can finish creating a raw batch without waiting for a worker.

**Why send only a batch ID?** Batch files are stored on a shared Docker volume. The message stays small and workers retrieve the batch by ID.

**What is idempotency?** Repeating a batch should not create duplicate records. Primary/unique keys and PostgreSQL upserts enforce this for listings, VINs and recall campaign numbers.

**How is fault tolerance shown?** Failed deliveries are retried up to three attempts and then routed to a dead-letter queue. A worker acknowledges only after database processing succeeds.

**How is scaling shown?** Multiple identical worker containers can consume the durable RabbitMQ queue concurrently.

**What does the recall count mean?** It counts recall campaigns matched by make/model/year. It does not establish that an individual VIN is affected.

**What does MPG mean here?** EPA combined fuel economy is a reference estimate. It is not odometer mileage and may not match a Pakistan-market variant.

**What does break-even days mean?** Sale price divided by daily rental rate, rounded up. It compares listed price only and excludes other ownership costs.

**What happens if an API is unavailable?** The raw batch stores an error status for that source and the listing can still be processed with missing reference fields.

**Why use a sample CSV?** The proposal defines a team-prepared sample inventory and excludes scraping dealership sites or claiming real-time stock.

**What has been tested?** State the exact tests run. Offline unit tests can run without Docker. Docker/API end-to-end checks require a machine with Docker and network access; do not claim they passed unless actually run.
