import asyncio, json
from decimal import Decimal
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
from shared.db import connect, init_db

app=FastAPI(title="MotorAdda API",version="1.0.0",description="Academic vehicle listings and data-pipeline prototype")
REQUESTS=Counter("motoradda_api_requests_total","API requests",["endpoint"])

@app.on_event("startup")
def startup(): init_db()

@app.get("/health")
def health():
    with connect() as conn: conn.execute("SELECT 1")
    return {"status":"ok","service":"motoradda-api"}

@app.get("/api/listings")
def listings(q: str="",availability: str=""):
    REQUESTS.labels("listings").inc()
    sql="""SELECT l.listing_id,l.sale_price,l.daily_rent_rate,l.availability,l.odometer_km,v.vin,v.make,v.model,v.model_year,v.body_class,v.combined_mpg,v.co2,(SELECT COUNT(*) FROM recalls r WHERE lower(r.make)=lower(v.make) AND lower(r.model)=lower(v.model) AND r.model_year=v.model_year) AS recall_count FROM listings l JOIN vehicles v ON v.vehicle_id=l.vehicle_id WHERE (%s='' OR concat_ws(' ',l.listing_id,v.vin,v.make,v.model,v.model_year::text) ILIKE %s) AND (%s='' OR lower(l.availability)=lower(%s)) ORDER BY l.listing_id"""
    with connect() as conn: rows=conn.execute(sql,(q,f"%{q}%",availability,availability)).fetchall()
    return [dict(x) for x in rows]

@app.get("/api/listings/{listing_id}")
def listing_detail(listing_id: str,days: int=Query(7,ge=1,le=365)):
    with connect() as conn:
        row=conn.execute("""SELECT l.*,v.vin,v.make,v.model,v.model_year,v.body_class,v.combined_mpg,v.co2,v.vpic_data,v.fuel_economy_data,(SELECT COUNT(*) FROM recalls r WHERE lower(r.make)=lower(v.make) AND lower(r.model)=lower(v.model) AND r.model_year=v.model_year) AS recall_count FROM listings l JOIN vehicles v ON v.vehicle_id=l.vehicle_id WHERE l.listing_id=%s""",(listing_id,)).fetchone()
    if not row: raise HTTPException(404,"Listing not found")
    data=dict(row); rent=Decimal(data["daily_rent_rate"])*days
    data["rental_days"]=days; data["rental_estimate"]=str(rent)
    data["price_only_break_even_days"]=int((Decimal(data["sale_price"])/Decimal(data["daily_rent_rate"])).to_integral_value(rounding="ROUND_CEILING"))
    return data

@app.get("/api/batches")
def batches():
    with connect() as conn: rows=conn.execute("SELECT batch_id,status,attempts,record_count,error,created_at,updated_at FROM batches ORDER BY created_at DESC LIMIT 30").fetchall()
    return [dict(x) for x in rows]

@app.get("/metrics")
def metrics(): return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)

@app.websocket("/ws/activity")
async def websocket_activity(ws: WebSocket):
    await ws.accept(); last=None
    try:
        while True:
            with connect() as conn: rows=conn.execute("SELECT batch_id,status,attempts,record_count,updated_at FROM batches ORDER BY updated_at DESC LIMIT 10").fetchall()
            snapshot=json.dumps([dict(x) for x in rows],default=str)
            if snapshot!=last: await ws.send_text(snapshot); last=snapshot
            await asyncio.sleep(2)
    except WebSocketDisconnect: return

@app.get("/",response_class=HTMLResponse)
def dashboard(): return HTMLResponse(Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8"))
