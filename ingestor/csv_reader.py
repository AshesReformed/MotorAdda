import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED = {"listing_id", "VIN", "make", "model", "model_year", "sale_price", "daily_rent_rate", "availability"}

def read_inventory(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Inventory CSV not found: {path}")
    valid, invalid = [], []
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        missing = REQUIRED - fields
        if missing:
            raise ValueError("Missing required CSV columns: " + ", ".join(sorted(missing)))
        for line, raw_row in enumerate(reader, start=2):
            if raw_row is None:
                invalid.append({"line": line, "row": {}, "errors": ["CSV row could not be read"]})
                continue
            extra = raw_row.pop(None, None)
            row = {k: (v.strip() if isinstance(v, str) else "") for k, v in raw_row.items()}
            errors = []
            if extra:
                errors.append("row contains extra values beyond the CSV header")
            vin = (row.get("VIN") or "").upper()
            if len(vin) != 17 or not (vin.isascii() and vin.isalnum()) or any(ch in vin for ch in "IOQ"):
                errors.append("VIN must be 17 characters and cannot contain I, O or Q")
            try:
                year = int(row.get("model_year") or "")
                if not 1886 <= year <= 2100:
                    errors.append("model_year is outside supported range")
            except (ValueError, TypeError):
                year = None
                errors.append("model_year must be an integer")
            amounts = {}
            for key in ("sale_price", "daily_rent_rate"):
                try:
                    amounts[key] = Decimal(row.get(key) or "")
                    if not amounts[key].is_finite():
                        errors.append(f"{key} must be finite")
                    elif amounts[key] <= 0:
                        errors.append(f"{key} must be positive")
                except (InvalidOperation, TypeError, ValueError):
                    errors.append(f"{key} must be numeric")
            if not row.get("listing_id"):
                errors.append("listing_id is required")
            if not row.get("make") or not row.get("model"):
                errors.append("make and model are required")
            if errors:
                invalid.append({"line": line, "row": row, "errors": errors})
                continue
            row["VIN"] = vin
            row["make"] = row["make"].title()
            row["model_year"] = year
            row["sale_price"] = str(amounts["sale_price"])
            row["daily_rent_rate"] = str(amounts["daily_rent_rate"])
            row["availability"] = (row.get("availability") or "unknown").lower()
            valid.append(row)
    return valid, invalid
