# Test report

## Earlier verified baseline

The original offline suite contained 8 tests and passed in the preparation environment:

```text
8 passed
```

Python bytecode compilation, Grafana dashboard JSON parsing, and YAML syntax checks also passed for the earlier project snapshot.

## Current automated checks

GitHub Actions builds the application Docker image with development test dependencies and runs `python -m pytest -q` inside that image. The suite covers CSV validation, API menu response normalization, API caching, staged-batch processing, and worker processor behavior.

The latest workflow result should be checked in the repository's Actions tab before reporting a pass. Do not infer a successful run from the workflow file alone.

## Not yet verified as a full live deployment

- Docker Compose startup with real PostgreSQL and RabbitMQ services.
- Three-worker load distribution and Prometheus DNS discovery in a running Compose network.
- Live NHTSA and FuelEconomy.gov API calls for the chosen sample vehicles.
- Full end-to-end retry/dead-letter behavior with real RabbitMQ.
- Grafana dashboard rendering against live metrics.

Do not describe these checks as passing until they have actually run on a machine with Docker and network access.
