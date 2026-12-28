import tempfile
import pytest
from worker.processor import process_batch

def test_missing_batch_payload_fails_clearly():
    with tempfile.TemporaryDirectory() as folder:
        with pytest.raises(FileNotFoundError,match="Batch payload missing"):
            process_batch("unknown",folder)
