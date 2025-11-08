# demo4_weather_marketing.py
# Given a city name get weather information -> generate ad copy
import os, json, requests, statistics
from utility.utils_workflow import llm_json
UA = os.getenv("USER_AGENT","Session7/1.0")


def geocode(city: str):
    url = f"https://nominatim.openstreetmap.org/search?q={city}&format=json&limit=1"
    r = requests.get(url, timeout=15, headers={"User-Agent": UA}); r.raise_for_status()
    data = r.json()
    if not data: raise ValueError("City not found")
    return float(data[0]["lat"]), float(data[0]["lon"])


def forecast(lat: float, lon: float):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=precipitation_probability,temperature_2m&forecast_days=1"
    r = requests.get(url, timeout=15, headers={"User-Agent": UA}); r.raise_for_status()
    return r.json()

def run(city="Bengaluru"):
    lat, lon = geocode(city)
    fc = forecast(lat, lon)
    probs = fc["hourly"]["precipitation_probability"]
    avg_rain = statistics.mean(probs)

    branch = "rain" if avg_rain >= 40 else "clear"
    prompt = f"""Write 2 short ad copies for an e-commerce apparel brand in {city}.
    Weather branch = {branch}. If rain, offer waterproof/hooded; if clear, summer/casual.
    Each copy <= 180 chars. Return JSON {{"copies":["...","..."]}}."""
    result = llm_json(prompt)
    out = {"city": city, "avg_precip_prob": avg_rain, "branch": branch, "ads": result.get("copies",[])}
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    run()
