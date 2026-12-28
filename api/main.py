import asyncio, json
from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import JSONResponse
from starlette.responses import Response
from shared.db import DatabaseUnavailable, connect, init_db

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app=FastAPI(title="MotorAdda API",version="1.0.0",description="Academic vehicle listings and data-pipeline prototype",lifespan=lifespan)
REQUESTS=Counter("motoradda_api_requests_total","API requests",["endpoint"])

@app.exception_handler(DatabaseUnavailable)
def database_unavailable(request, exc):
    return JSONResponse({"detail":"Database unavailable"},status_code=503)

def query():
    return connect(retries=1)

def recent_batches():
    with query() as conn:
        rows=conn.execute("SELECT batch_id,status,attempts,record_count,updated_at FROM batches ORDER BY updated_at DESC LIMIT 10").fetchall()
    return json.dumps(rows,default=str)

@app.get("/health")
def health():
    with query() as conn:
        conn.execute("SELECT 1")
    return {"status":"ok","service":"motoradda-api"}

@app.get("/api/listings")
def listings(q: str="", availability: str="", sale_min: Decimal|None=None, sale_max: Decimal|None=None,
             rent_min: Decimal|None=None, rent_max: Decimal|None=None):
    REQUESTS.labels("listings").inc()
    sql="""SELECT l.listing_id,l.sale_price,l.daily_rent_rate,l.availability,l.odometer_km,
    v.vin,v.make,v.model,v.model_year,v.body_class,v.combined_mpg,v.co2,
    CASE WHEN v.recalls_available IS NULL THEN NULL ELSE
      (SELECT COUNT(*) FROM vehicle_recalls vr WHERE vr.vehicle_id=v.vehicle_id) END AS recall_count
    FROM listings l JOIN vehicles v ON v.vehicle_id=l.vehicle_id
    WHERE (%s='' OR concat_ws(' ',l.listing_id,v.vin,v.make,v.model,v.model_year::text) ILIKE %s)
      AND (%s='' OR lower(l.availability)=lower(%s))
      AND (%s::numeric IS NULL OR l.sale_price >= %s) AND (%s::numeric IS NULL OR l.sale_price <= %s)
      AND (%s::numeric IS NULL OR l.daily_rent_rate >= %s) AND (%s::numeric IS NULL OR l.daily_rent_rate <= %s)
    ORDER BY l.listing_id"""
    pattern=q.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")
    params=(q,f"%{pattern}%",availability,availability,sale_min,sale_min,sale_max,sale_max,rent_min,rent_min,rent_max,rent_max)
    with query() as conn:
        rows=conn.execute(sql,params).fetchall()
    return [dict(x) for x in rows]

@app.get("/api/listings/{listing_id}")
def listing_detail(listing_id: str,days: int=Query(7,ge=1,le=365)):
    REQUESTS.labels("listing_detail").inc()
    with query() as conn:
        row=conn.execute("""SELECT l.*,v.vin,v.make,v.model,v.model_year,v.body_class,v.combined_mpg,v.co2,
        v.vpic_data,v.fuel_economy_data,
        CASE WHEN v.recalls_available IS NULL THEN NULL ELSE
          (SELECT COUNT(*) FROM vehicle_recalls vr WHERE vr.vehicle_id=v.vehicle_id) END AS recall_count
        FROM listings l JOIN vehicles v ON v.vehicle_id=l.vehicle_id WHERE l.listing_id=%s""",(listing_id,)).fetchone()
    if not row:
        raise HTTPException(404,"Listing not found")
    data=dict(row)
    rent_rate=Decimal(data["daily_rent_rate"])
    data["rental_days"]=days
    data["rental_estimate"]=str(rent_rate*days)
    data["price_only_break_even_days"]=int((Decimal(data["sale_price"])/rent_rate).to_integral_value(rounding="ROUND_CEILING"))
    return data

@app.get("/api/batches")
def batches():
    REQUESTS.labels("batches").inc()
    with query() as conn:
        rows=conn.execute("SELECT batch_id,status,attempts,record_count,error,created_at,updated_at FROM batches ORDER BY created_at DESC LIMIT 30").fetchall()
    return [dict(x) for x in rows]

@app.get("/metrics")
def metrics():
    return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)

@app.websocket("/ws/activity")
async def websocket_activity(ws: WebSocket):
    await ws.accept()
    last=None
    try:
        while True:
            snapshot=await asyncio.to_thread(recent_batches)
            if snapshot!=last:
                await ws.send_text(snapshot)
                last=snapshot
            try:
                message=await asyncio.wait_for(ws.receive(),timeout=2)
                if message["type"]=="websocket.disconnect":
                    return
            except asyncio.TimeoutError:
                pass
    except WebSocketDisconnect:
        return
    except DatabaseUnavailable:
        await ws.close(code=1011)

@app.get("/",response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8"))
