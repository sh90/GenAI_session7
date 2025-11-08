# demo3_expense_fx_audit.py
# Run audit on expense data
import os, json, csv, requests, math
from datetime import datetime
from utility.utils_workflow import llm_json
UA = os.getenv("USER_AGENT","Session7/1.0")

CSV_PATH = os.getenv("EXPENSES_CSV","expenses.csv")  # columns: date,amount,currency,category,desc

def fx_rate(date_iso: str, base: str, symbols: str = "USD") -> float:
    """
    Get a historical FX rate via Frankfurter (no API key).
    - Falls back to latest if the specific date has no rates (e.g., weekend/holiday).
    - Returns 1.0 if base == symbols.
    """
    base = (base or "").upper()
    symbols = (symbols or "").upper()
    if base == symbols:
        return 1.0

    # Historical first
    url_hist = f"https://api.frankfurter.app/{date_iso}"
    params = {"from": base, "to": symbols, "amount": 1}  # amount=1 -> rate
    try:
        r = requests.get(url_hist, params=params, timeout=15, headers={"User-Agent": UA})
        r.raise_for_status()
        data = r.json()
        rate = data.get("rates", {}).get(symbols)
        if rate is not None:
            return float(rate)
    except Exception:
        pass  # fall through to /latest

    # Fallback: latest available
    url_latest = "https://api.frankfurter.app/latest"
    r2 = requests.get(url_latest, params=params, timeout=15, headers={"User-Agent": UA})
    r2.raise_for_status()
    data2 = r2.json()
    rate2 = data2.get("rates", {}).get(symbols)
    if rate2 is None:
        raise ValueError(f"FX rate not found for {base}->{symbols} (date {date_iso} or latest).")
    return float(rate2)

def run():
    rows = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader: rows.append(r)

    reviewed = []
    for r in rows:
        date_iso = datetime.fromisoformat(r["date"]).date().isoformat()
        amt = float(r["amount"]); cur = r["currency"].upper()
        rate = 1.0 if cur=="USD" else fx_rate(date_iso, cur, "USD")
        usd = amt*rate

        flag = "ok"
        # Branching rules:
        if usd > 1000 and r["category"].lower() in {"meals","misc"}:
            flag = "needs_review"
        if usd > 5000:
            flag = "finance_approval"

        reviewed.append({
            "date": date_iso, "amount": amt, "currency": cur, "usd": round(usd,2),
            "category": r["category"], "desc": r["desc"], "flag": flag
        })

    # Optional: LLM suggests policy notes for flagged items
    flagged = [x for x in reviewed if x["flag"] != "ok"][:10]
    if flagged:
        prompt = "Give concise compliance notes for these expenses:\n" + json.dumps(flagged, ensure_ascii=False)
        notes = llm_json(prompt)
        print("# Suggested notes:\n", json.dumps(notes, indent=2, ensure_ascii=False))

    print(json.dumps(reviewed[:50], indent=2, ensure_ascii=False))

if __name__ == "__main__":
    run()
