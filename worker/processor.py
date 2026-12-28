import json
from pathlib import Path
from shared.db import connect

def _number(value):
    try: return float(value) if value not in (None, "", "N/A") else None
    except (TypeError, ValueError): return None

def process_batch(batch_id, raw_root):
    folder=Path(raw_root)/batch_id; records_path=folder/"records.jsonl"
    if not records_path.exists(): raise FileNotFoundError(f"Batch payload missing: {records_path}")
    with connect() as conn:
        conn.execute("UPDATE batches SET status='processing', attempts=attempts+1, updated_at=NOW() WHERE batch_id=%s",(batch_id,))
        with records_path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip(): continue
                item=json.loads(line); listing=item["listing"]
                vpic=item.get("vpic",{}).get("data") or {}; fuel=item.get("fuel_economy",{}).get("data") or {}
                vin=listing["VIN"]; make=vpic.get("Make") or listing["make"]; model=vpic.get("Model") or listing["model"]
                try: model_year=int(vpic.get("ModelYear") or listing["model_year"])
                except (TypeError,ValueError): model_year=listing["model_year"]
                body=vpic.get("BodyClass"); mpg=_number(fuel.get("comb08") or fuel.get("comb08U")); co2=_number(fuel.get("co2TailpipeGpm"))
                cur=conn.execute("""INSERT INTO vehicles(vin,make,model,model_year,body_class,combined_mpg,co2,vpic_data,fuel_economy_data) VALUES(%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb) ON CONFLICT(vin) DO UPDATE SET make=EXCLUDED.make,model=EXCLUDED.model,model_year=EXCLUDED.model_year,body_class=EXCLUDED.body_class,combined_mpg=EXCLUDED.combined_mpg,co2=EXCLUDED.co2,vpic_data=EXCLUDED.vpic_data,fuel_economy_data=EXCLUDED.fuel_economy_data,updated_at=NOW() RETURNING vehicle_id""",(vin,make,model,model_year,body,mpg,co2,json.dumps(item.get("vpic",{})),json.dumps(item.get("fuel_economy",{}))))
                vehicle_id=cur.fetchone()["vehicle_id"]
                conn.execute("""INSERT INTO listings(listing_id,vehicle_id,sale_price,daily_rent_rate,availability,odometer_km) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(listing_id) DO UPDATE SET vehicle_id=EXCLUDED.vehicle_id,sale_price=EXCLUDED.sale_price,daily_rent_rate=EXCLUDED.daily_rent_rate,availability=EXCLUDED.availability,odometer_km=EXCLUDED.odometer_km""",(listing["listing_id"],vehicle_id,listing["sale_price"],listing["daily_rent_rate"],listing["availability"],listing.get("odometer_km")))
                for recall in (item.get("recalls",{}).get("data") or []):
                    campaign=str(recall.get("NHTSACampaignNumber") or recall.get("nhtsaCampaignNumber") or "").strip()
                    if not campaign: continue
                    conn.execute("""INSERT INTO recalls(campaign_number,make,model,model_year,summary,remedy,raw_data) VALUES(%s,%s,%s,%s,%s,%s,%s::jsonb) ON CONFLICT(campaign_number) DO UPDATE SET summary=EXCLUDED.summary,remedy=EXCLUDED.remedy,raw_data=EXCLUDED.raw_data,updated_at=NOW()""",(campaign,recall.get("Make",make),recall.get("Model",model),recall.get("ModelYear",model_year),recall.get("Summary") or recall.get("Component"),recall.get("Remedy") or recall.get("Consequence"),json.dumps(recall)))
        conn.execute("UPDATE batches SET status='done',error=NULL,updated_at=NOW() WHERE batch_id=%s",(batch_id,)); conn.commit()
    manifest=folder/"manifest.json"
    if manifest.exists():
        data=json.loads(manifest.read_text(encoding="utf-8")); data["status"]="done"; manifest.write_text(json.dumps(data,indent=2),encoding="utf-8")
