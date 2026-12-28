import json
from pathlib import Path

import worker.processor as processor
from ingestor.staging import create_batch


class FakeCursor:
    def fetchone(self):
        return {"vehicle_id": 42}


class FakeConnection:
    def __init__(self):
        self.statements = []
        self.committed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        return FakeCursor()

    def commit(self):
        self.committed = True


def test_staged_batch_is_processed_offline(tmp_path, monkeypatch):
    listing = {
        "listing_id": "MA-TEST-1",
        "VIN": "1HGCM82633A004352",
        "make": "Honda",
        "model": "Accord",
        "model_year": 2003,
        "sale_price": "4200000",
        "daily_rent_rate": "8500",
        "availability": "available",
    }
    api_record = {
        "listing": listing,
        "vpic": {"ok": False, "raw": None, "data": None, "error": "offline"},
        "recalls": {"ok": True, "raw": "[]", "data": [{"NHTSACampaignNumber": "23V001", "Summary": "Example recall"}]},
        "fuel_economy": {"ok": False, "raw": None, "data": None, "error": "offline"},
    }
    batch_id, folder = create_batch(tmp_path, [listing], [], [api_record])
    fake_db = FakeConnection()
    monkeypatch.setattr(processor, "connect", lambda: fake_db)

    processor.process_batch(batch_id, tmp_path)

    sql = "\n".join(statement for statement, _ in fake_db.statements).lower()
    assert "insert into vehicles" in sql
    assert "insert into listings" in sql
    assert "insert into recalls" in sql
    assert "insert into vehicle_recalls" in sql
    assert "set status='done'" in sql
    assert fake_db.committed
    manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "done"
