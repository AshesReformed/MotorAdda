import requests
from shared.config import API_TIMEOUT_SECONDS

SESSION = requests.Session()
HEADERS = {"User-Agent": "MotorAddaAcademicPrototype/1.0 (student project)"}

def _get(url, params=None):
    response = SESSION.get(url, params=params, timeout=API_TIMEOUT_SECONDS, headers=HEADERS)
    response.raise_for_status()
    return response.text, response.json()

def _menu_items(payload):
    """FuelEconomy.gov may return menuItem as a list or a single object."""
    items = payload.get("menuItem", [])
    if isinstance(items, dict):
        return [items]
    if isinstance(items, list):
        return [item for item in items if isinstance(item, dict)]
    return []

def fetch_vpic(vin, year=None):
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValuesExtended/{vin}"
    raw, data = _get(url, {"format": "json", "modelyear": year} if year else {"format": "json"})
    results = data.get("Results", [])
    return raw, (results[0] if results else {})

def fetch_recalls(make, model, year):
    url = "https://api.nhtsa.gov/recalls/recallsByVehicle"
    raw, data = _get(url, {"make": make, "model": model, "modelYear": year})
    return raw, data.get("results", []) or []

def fetch_fuel_economy(make, model, year):
    base = "https://www.fueleconomy.gov/ws/rest/vehicle/menu"
    _, years = _get(f"{base}/year", {"format": "json"})
    if not any(str(x.get("value")) == str(year) for x in _menu_items(years)):
        return '{"status":"no_year_match"}', None
    _, makes = _get(f"{base}/make", {"year": year, "format": "json"})
    match_make = next((x.get("value") for x in _menu_items(makes) if str(x.get("text", "")).casefold() == make.casefold()), None)
    if not match_make:
        return '{"status":"no_make_match"}', None
    _, models = _get(f"{base}/model", {"year": year, "make": match_make, "format": "json"})
    match_model = next((x.get("value") for x in _menu_items(models) if str(x.get("text", "")).casefold() == model.casefold()), None)
    if not match_model:
        return '{"status":"no_model_match"}', None
    _, options = _get(f"{base}/options", {"year": year, "make": match_make, "model": match_model, "format": "json"})
    option_items = _menu_items(options)
    if not option_items:
        return '{"status":"no_vehicle_option"}', None
    vehicle_id = option_items[0].get("value")
    raw, vehicle = _get(f"https://www.fueleconomy.gov/ws/rest/vehicle/{vehicle_id}", {"format": "json"})
    return raw, vehicle

def safe_fetch(fn, *args):
    try:
        raw, parsed = fn(*args)
        return {"ok": True, "raw": raw, "data": parsed}
    except Exception as exc:
        return {"ok": False, "raw": None, "data": None, "error": f"{type(exc).__name__}: {exc}"}
