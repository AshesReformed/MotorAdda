# Test report

## Verified before the latest proposal-alignment updates

The original offline suite contained 8 tests and passed in the preparation environment:

```text
8 passed
```

Python bytecode compilation, Grafana dashboard JSON parsing, and YAML syntax checks also passed for the earlier project snapshot.

## Added in the latest update

Two additional offline tests were added:
- `test_ingestor_cache.py`: checks that duplicate listings reuse one vPIC, recall, and fuel-economy lookup per unique vehicle/reference tuple.
- `test_pipeline_integration.py`: stages a batch and passes it through the worker processor with a mocked database connection.

A GitHub Actions workflow now runs `pytest -q` on pushes and pull requests. The latest workflow result has not yet been reported here, so these new tests should be treated as pending until the Actions run completes.

## Not yet verified

- Docker Compose build/start and multi-worker deployment.
- Live NHTSA and FuelEconomy.gov API calls.
- End-to-end PostgreSQL/RabbitMQ operation.
- Prometheus discovery of every worker replica in the running Compose network.

Do not describe these checks as passing until they have actually run on a machine with Docker and network access.
