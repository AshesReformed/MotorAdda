import os
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://motoradda:motoradda_dev_password@localhost:5432/motoradda")
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/%2F")
RAW_BATCH_DIR = os.getenv("RAW_BATCH_DIR", "data/raw")
INVENTORY_PATH = os.getenv("INVENTORY_PATH", "data/inbox/inventory.csv")
ENABLE_EXTERNAL_APIS = os.getenv("ENABLE_EXTERNAL_APIS", "false").lower() == "true"
API_TIMEOUT_SECONDS = float(os.getenv("API_TIMEOUT_SECONDS", "12"))
MAX_DELIVERY_ATTEMPTS = int(os.getenv("MAX_DELIVERY_ATTEMPTS", "3"))
WORKER_PREFETCH = max(1, int(os.getenv("WORKER_PREFETCH", "1")))
PUSHGATEWAY_URL = os.getenv("PUSHGATEWAY_URL", "http://localhost:9091")
