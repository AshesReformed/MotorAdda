# MotorAdda — Vehicle Listings & Data Pipeline

**Course prototype** by Muhammad Hamza Yaseen (Roll #283) and Hassan Saeed (Roll #306).

MotorAdda is a small prepared-inventory comparison prototype. It enriches sample listings with public reference data, processes batches asynchronously, stores results in PostgreSQL, and displays them in a browser dashboard. It is not a live commercial marketplace and does not scrape dealership websites.

## Architecture

```text
CSV inbox + public APIs
        |
        v
  Scheduled ingestor
        |-- timestamped raw batch folder (shared Docker volume)
        |-- batch status in PostgreSQL
        `-- batch_id message in RabbitMQ
                    |
          WORKER_COUNT identical workers
                    |
                    v
       PostgreSQL (batches, vehicles, listings, recalls)
                    |
             FastAPI + WebSocket
                    |
              Browser dashboard

Prometheus scrapes API and every worker; Pushgateway receives ingestor metrics;
Grafana loads its dashboard and data source from provisioning files.
```

## Quick start

1. Install Docker Desktop and start it.
2. Clone or download this repository and open a terminal in its root folder.
3. Copy `.env.example` to `.env`.
4. Run `docker compose up --build -d`.
5. Open:
   - Dashboard: http://localhost:8000
   - API docs: http://localhost:8000/docs
   - RabbitMQ management: http://localhost:15672 (guest / guest)
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3000 (admin / admin)

The ingestor processes the CSV once at startup, then checks it every `INGEST_INTERVAL_SECONDS`. After that, a new batch is created only when the CSV content changes; restarting the ingestor processes the file again. Set `RUN_ONCE=true` in `.env` to make the ingestor exit after one pass.

## Scaling

Set `WORKER_COUNT=3` in `.env` and run `docker compose up --build -d`. To change the number of identical workers, update `WORKER_COUNT` and run the command again. Prometheus uses Docker DNS service discovery to scrape each worker replica on port 9101.

## Demo data and APIs

Edit `data/inbox/inventory.csv`. Required columns:

`listing_id,VIN,make,model,model_year,sale_price,daily_rent_rate,availability`

Use valid 17-character VINs for meaningful vPIC decoding. The included VINs are demo examples; replace them before expecting decoded vehicle details. Prices and rental rates are sample values, not market quotations.

For each unique VIN/reference tuple, the ingestor requests:
- NHTSA vPIC VIN decode (`DecodeVinValuesExtended`)
- NHTSA recalls by make/model/model year
- FuelEconomy.gov vehicle reference data (best-effort; not every market/model will match)

Original API response text or a structured error record is retained in the raw batch. Repeated listings for the same vehicle reuse the API response during that ingestion pass. API failures do not discard a valid listing. Fuel economy is an EPA reference estimate, not odometer mileage or guaranteed real-world performance. A make/model/year recall match is not proof that an individual VIN is affected.

Set `ENABLE_EXTERNAL_APIS=false` for a deterministic offline demo. In this mode, reference fields are marked as skipped.

## Reliability and monitoring

- **Decoupling:** the ingestor writes a raw batch and publishes only its batch ID to RabbitMQ; workers read the shared batch volume.
- **Parallelism:** `WORKER_COUNT` controls the number of identical worker replicas.
- **Retries:** failed processing attempts are retried up to three times, then routed to the dead-letter queue.
- **Idempotency:** database unique keys and PostgreSQL upserts prevent duplicate vehicles, listings and recall campaigns.
- **Observability:** API and per-worker Prometheus metrics, Pushgateway for ingestor metrics, and a provisioned Grafana dashboard.
- **Live activity:** the API checks batch state every two seconds and pushes it over a WebSocket when it changes.

## Tests

With Python 3.11+:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
```

Most tests run offline. Database tests are skipped unless `TEST_DATABASE_URL` points to a disposable PostgreSQL database. **They empty its tables**, so never point it at data you want to keep.

```bash
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/motoradda_test pytest -q
```

## API endpoints

- `GET /health`
- `GET /api/listings?q=&availability=`
- `GET /api/listings/{listing_id}`
- `GET /api/batches`
- `GET /metrics`
- `WS /ws/activity`

## Scope and limitations

External reference datasets are primarily US-market-oriented; Pakistan-market variants may not match. Missing fields are shown as unavailable. EPA fuel-economy estimates are reference values. Recall campaigns returned for a model/year are model-level context unless a VIN-specific check is explicitly performed. Rent-versus-buy calculations compare listed prices only and exclude fuel, maintenance, insurance, taxes, financing, resale value, fees, and rental mileage limits.
