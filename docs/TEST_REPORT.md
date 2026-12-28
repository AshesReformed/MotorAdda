# Test report

Last checked in the preparation environment on 28 December 2026.

| Check | Result | Notes |
|---|---|---|
| Python bytecode compilation | PASS | `python -m compileall -q api ingestor shared worker tests` |
| Offline unit tests | PASS — 8 tests | `pytest -q` |
| Grafana dashboard JSON parse | PASS | Parsed with Python `json` |
| Docker Compose and monitoring YAML parse | PASS | Parsed with PyYAML |
| Docker Compose build/start | NOT RUN | Docker CLI was not installed in the preparation environment |
| Live public API calls | NOT RUN | Network access to external API/package hosts was unavailable |
| PostgreSQL/RabbitMQ end-to-end test | NOT RUN | Requires Docker services or separately provisioned services |

Do not describe unrun checks as passing. Run them on a machine with Docker and internet access before presenting the system as a live deployment.
