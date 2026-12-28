from ingestor.csv_reader import read_inventory

HEADER="listing_id,VIN,make,model,model_year,sale_price,daily_rent_rate,availability\n"
VALID="L1,1HGCM82633A004352,HONDA,Civic,2020,100000,2000,Available\n"

def test_incomplete_row_is_logged_and_next_row_is_processed(tmp_path):
    path=tmp_path/"inventory.csv"
    path.write_text(HEADER+"L-bad,\n"+VALID,encoding="utf-8")
    rows,invalid=read_inventory(path)
    assert len(rows)==1
    assert len(invalid)==1
    assert invalid[0]["line"]==2
    assert any(error.startswith("VIN must be 17 characters") for error in invalid[0]["errors"])
