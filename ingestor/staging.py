import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

def create_batch(raw_root, inventory_rows, invalid_rows, api_records):
    batch_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "_" + uuid4().hex[:8]
    folder = Path(raw_root) / batch_id
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "records.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in api_records), encoding="utf-8")
    (folder / "invalid_rows.json").write_text(json.dumps(invalid_rows, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest = {"batch_id": batch_id, "created_at": datetime.now(timezone.utc).isoformat(), "status": "pending", "valid_listings": len(inventory_rows), "invalid_rows": len(invalid_rows), "api_note": "Raw API response text is stored per source when available; model-level recall matches do not establish VIN applicability."}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return batch_id, folder
