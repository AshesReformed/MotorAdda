# MotorAdda — Vehicle Listings & Data Pipeline

Academic prototype by Muhammad Hamza Yaseen (Roll #283) and Hassan Saeed (Roll #306).

MotorAdda ingests a prepared vehicle inventory, optionally enriches records with public vehicle reference APIs, processes jobs through RabbitMQ workers, stores results in PostgreSQL, and exposes a FastAPI/WebSocket dashboard. It is a course prototype, not a live marketplace.

## Quick start

1. Install Docker Desktop.
2. Copy `.env.example` to `.env`.
3. Run `docker compose up --build -d`.
4. Open the dashboard at http://localhost:8000 and API docs at http://localhost:8000/docs. Grafana is at http://localhost:3000 and RabbitMQ management is at http://localhost:15672.

The default setup supports an offline demo. Set `ENABLE_EXTERNAL_APIS=true` in `.env` to enable best-effort public API enrichment.

## Data notes

- Replace demo VINs with valid VINs for meaningful NHTSA vPIC decoding.
- FuelEconomy.gov provides EPA reference fuel-economy estimates, not odometer mileage or guaranteed real-world results.
- A make/model/year recall match does not prove an individual VIN is affected.
- External reference data is primarily US-market-oriented; Pakistan-market variants may not match.

## Tests

Install development requirements and run `pytest -q`. Unit tests are offline; live API and Docker deployment require separate verification.
