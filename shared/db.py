import time
from shared.config import DATABASE_URL

class DatabaseUnavailable(RuntimeError):
    """Raised when PostgreSQL cannot be reached within the configured retry window."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS batches (
 batch_id TEXT PRIMARY KEY, source TEXT NOT NULL DEFAULT 'inventory.csv',
 status TEXT NOT NULL CHECK (status IN ('pending','processing','done','failed')),
 attempts INTEGER NOT NULL DEFAULT 0, record_count INTEGER NOT NULL DEFAULT 0,
 error TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS vehicles (
 vehicle_id BIGSERIAL PRIMARY KEY, vin TEXT UNIQUE NOT NULL,
 make TEXT, model TEXT, model_year INTEGER, body_class TEXT,
 combined_mpg DOUBLE PRECISION, co2 DOUBLE PRECISION,
 recalls_available BOOLEAN, vpic_data JSONB, fuel_economy_data JSONB,
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS recalls_available BOOLEAN;
CREATE TABLE IF NOT EXISTS listings (
 listing_id TEXT PRIMARY KEY, vehicle_id BIGINT NOT NULL REFERENCES vehicles(vehicle_id),
 sale_price NUMERIC(14,2) NOT NULL, daily_rent_rate NUMERIC(12,2) NOT NULL,
 availability TEXT NOT NULL, odometer_km INTEGER, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS recalls (
 campaign_number TEXT PRIMARY KEY, make TEXT, model TEXT, model_year INTEGER,
 summary TEXT, remedy TEXT, raw_data JSONB, updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE recalls ADD COLUMN IF NOT EXISTS make TEXT;
ALTER TABLE recalls ADD COLUMN IF NOT EXISTS model TEXT;
ALTER TABLE recalls ADD COLUMN IF NOT EXISTS model_year INTEGER;
ALTER TABLE recalls ADD COLUMN IF NOT EXISTS summary TEXT;
ALTER TABLE recalls ADD COLUMN IF NOT EXISTS remedy TEXT;
ALTER TABLE recalls ADD COLUMN IF NOT EXISTS raw_data JSONB;
CREATE TABLE IF NOT EXISTS vehicle_recalls (
 vehicle_id BIGINT NOT NULL REFERENCES vehicles(vehicle_id) ON DELETE CASCADE,
 campaign_number TEXT NOT NULL REFERENCES recalls(campaign_number) ON DELETE CASCADE,
 PRIMARY KEY (vehicle_id, campaign_number)
);
INSERT INTO vehicle_recalls(vehicle_id,campaign_number)
SELECT v.vehicle_id,r.campaign_number FROM vehicles v JOIN recalls r
 ON lower(r.make)=lower(v.make) AND lower(r.model)=lower(v.model) AND r.model_year=v.model_year
ON CONFLICT DO NOTHING;
CREATE INDEX IF NOT EXISTS idx_listings_availability ON listings(availability);
CREATE INDEX IF NOT EXISTS idx_listings_sale_price ON listings(sale_price);
CREATE INDEX IF NOT EXISTS idx_listings_rent_rate ON listings(daily_rent_rate);
CREATE INDEX IF NOT EXISTS idx_vehicles_make_model ON vehicles(make, model, model_year);
CREATE INDEX IF NOT EXISTS idx_vehicle_recalls_campaign ON vehicle_recalls(campaign_number);
"""

def connect(retries=30, delay=2):
    import psycopg
    from psycopg.rows import dict_row
    last = None
    for _ in range(retries):
        try:
            return psycopg.connect(DATABASE_URL, row_factory=dict_row)
        except Exception as exc:
            last = exc
            time.sleep(delay)
    raise DatabaseUnavailable(f"Database unavailable after {retries} attempts: {last}")

def init_db():
    # A transaction-scoped advisory lock serializes schema creation across services.
    with connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('motoradda_schema_init'))")
        for statement in SCHEMA.split(";"):
            if statement.strip():
                conn.execute(statement)
        conn.commit()
