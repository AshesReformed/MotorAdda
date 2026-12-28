import ingestor.main as ingestor_main


def test_enrichment_fetches_once_per_unique_vehicle(monkeypatch):
    calls = []
    monkeypatch.setattr(ingestor_main, "ENABLE_EXTERNAL_APIS", True)

    def fake_fetch(function, *args):
        calls.append((function.__name__, args))
        return {"ok": True, "raw": "{}", "data": {"source": function.__name__}}

    monkeypatch.setattr(ingestor_main, "safe_fetch", fake_fetch)
    rows = [
        {"listing_id": "L1", "VIN": "1HGCM82633A004352", "make": "Honda", "model": "Accord", "model_year": 2003},
        {"listing_id": "L2", "VIN": "1HGCM82633A004352", "make": "HONDA", "model": "Accord", "model_year": 2003},
    ]

    enriched = ingestor_main.enrich_rows(rows)

    assert len(enriched) == 2
    assert [name for name, _ in calls].count("fetch_vpic") == 1
    assert [name for name, _ in calls].count("fetch_recalls") == 1
    assert [name for name, _ in calls].count("fetch_fuel_economy") == 1
    assert enriched[0]["vpic"] == enriched[1]["vpic"]
