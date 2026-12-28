import json
import tempfile
from ingestor.staging import create_batch

def test_staging_writes_batch_files():
    with tempfile.TemporaryDirectory() as folder:
        row={"listing_id":"L1","VIN":"1HGCM82633A004352"}
        record={"listing":row,"vpic":{"ok":False,"error":"offline"}}
        batch_id,path=create_batch(folder,[row],[],[record])
        assert path.name==batch_id
        assert json.loads((path/"manifest.json").read_text())["status"]=="pending"
        assert json.loads((path/"records.jsonl").read_text())==record
        assert (path/"invalid_rows.json").exists()
