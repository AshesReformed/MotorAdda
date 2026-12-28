# Test report

## Earlier verified baseline

The original offline suite contained 8 tests and passed in the preparation environment:

```text
8 passed
```

Python bytecode compilation, Grafana dashboard JSON parsing, and YAML syntax checks also passed for the earlier project snapshot.

## Current automated checks

GitHub Actions runs the offline suite inside the application image, and the full suite against PostgreSQL 16 in a second job. Check the repository's Actions tab for the latest result.

## Verified locally (29 December 2026)

- 26 tests passed with a real PostgreSQL server.
- One API, one worker and one ingestor pass with real PostgreSQL and RabbitMQ: the sample batch reached `done`.
- A batch with a missing payload was attempted three times and then dead-lettered.

## Not yet verified

- Docker image build and Docker Compose startup.
- Three-worker load distribution and Prometheus DNS discovery.
- Live NHTSA and FuelEconomy.gov API calls.
- Dashboard in a browser and Grafana panels against live metrics.
