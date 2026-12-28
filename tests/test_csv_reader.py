import tempfile
from pathlib import Path
import pytest
from ingestor.csv_reader import read_inventory

HEADER="listing_id,VIN,make,model,model_year,sale_price,daily_rent_rate,availability\n"
VALID="L1,1HGCM82633A004352,HONDA,Civic,2020,100000,2000,Available\n"
def write_csv(text):
    tmp=tempfile.TemporaryDirectory(); path=Path(tmp.name)/"inventory.csv"; path.write_text(text,encoding="utf-8"); return tmp,path

def test_reads_and_normalises_valid_row():
    tmp,path=write_csv(HEADER+VALID)
    try:
        rows,invalid=read_inventory(path); assert len(rows)==1 and not invalid
        assert rows[0]["make"]=="Honda" and rows[0]["VIN"]=="1HGCM82633A004352"
        assert rows[0]["model_year"]==2020 and rows[0]["sale_price"]=="100000"
    finally: tmp.cleanup()

def test_missing_column_raises():
    tmp,path=write_csv("listing_id,make\nL1,Honda\n")
    try:
        with pytest.raises(ValueError,match="Missing required"): read_inventory(path)
    finally: tmp.cleanup()

def test_invalid_vin_is_separated():
    tmp,path=write_csv(HEADER+"L1,TOO-SHORT,Honda,Civic,2020,100000,2000,available\n")
    try:
        rows,invalid=read_inventory(path); assert not rows and len(invalid)==1
        assert "VIN must be 17 characters" in invalid[0]["errors"][0]
    finally: tmp.cleanup()

def test_zero_price_is_invalid():
    tmp,path=write_csv(HEADER+"L1,1HGCM82633A004352,Honda,Civic,2020,0,2000,available\n")
    try:
        rows,invalid=read_inventory(path); assert not rows and "sale_price must be positive" in invalid[0]["errors"]
    finally: tmp.cleanup()

def test_non_numeric_rent_is_invalid():
    tmp,path=write_csv(HEADER+"L1,1HGCM82633A004352,Honda,Civic,2020,100000,abc,available\n")
    try:
        rows,invalid=read_inventory(path); assert not rows and "daily_rent_rate must be numeric" in invalid[0]["errors"]
    finally: tmp.cleanup()

def test_missing_file_raises():
    with pytest.raises(FileNotFoundError): read_inventory("/definitely/missing/inventory.csv")
