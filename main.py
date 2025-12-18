from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import os
import requests
from datetime import datetime
from typing import Optional

# -------------------------------------------------
# APP
# -------------------------------------------------
app = FastAPI(
    title="Speciale Dealflow API",
    description="Team-wide dealflow management tool for Speciale Invest",
    version="2.0.0"
)

# -------------------------------------------------
# CONFIG
# -------------------------------------------------
AIRTABLE_API_KEY = os.environ.get("AIRTABLE_API_KEY")
BASE_ID = "appui84WgUDXCuc2T"

TABLES = {
    "2025": "tbl2Wkxw7fPTpo57z",
    "2024": "tbl9frqlfgMIydCps",
    "2023": "tblFoZbCcBlNtwsrH",
}

HEADERS = {
    "Authorization": f"Bearer {AIRTABLE_API_KEY}",
    "Content-Type": "application/json"
}

def get_url(year: str = "2025"):
    return f"https://api.airtable.com/v0/{BASE_ID}/{TABLES[year]}"

# -------------------------------------------------
# MODELS
# -------------------------------------------------
class StatusUpdate(BaseModel):
    deal_name: str
    new_status: str

class AddNote(BaseModel):
    deal_name: str
    note: str

class NewDeal(BaseModel):
    name: str
    category: str
    description: str
    founder: str
    website: Optional[str] = ""
    email: Optional[str] = ""
    funding_ask: Optional[float] = 0
    deal_origin: Optional[str] = "Website / Inbound"

# -------------------------------------------------
# HEALTH
# -------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok"}

# -------------------------------------------------
# CORE API
# -------------------------------------------------
@app.get("/get_deal")
def get_deal(deal_name: str):
    url = get_url("2025")
    params = {
        "filterByFormula": f"SEARCH(LOWER('{deal_name}'), LOWER({{Name}}))",
        "maxRecords": 1
    }

    r = requests.get(url, headers=HEADERS, params=params)
    data = r.json()

    if not data.get("records"):
        return {"found": False, "message": f"No deal found for '{deal_name}'"}

    f = data["records"][0]["fields"]

    return {
        "found": True,
        "deal": {
            "name": f.get("Name"),
            "status": f.get("Internal Status", []),
            "category": f.get("Category", []),
            "founder": f.get("Founder", "Unknown"),
            "description": f.get("Brief Description", ""),
            "funding_ask": f.get("Funding Ask", 0),
        }
    }

# -------------------------------------------------
# GOOGLE CHAT WEBHOOK (THE ONLY / POST)
# -------------------------------------------------
@app.post("/")
async def google_chat_webhook(request: Request):
    body = await request.json()

    event_type = body.get("type")

    # 1️⃣ REQUIRED: handle non-message events
    if event_type == "ADDED_TO_SPACE":
        return {
            "text": "👋 Hi! Speciale Dealflow Bot is live.\nTry: `get deal Futurix AI`"
        }

    if event_type != "MESSAGE":
        # Google Chat requires a valid response for ALL events
        return {}

    # 2️⃣ MESSAGE handling
    message = body.get("message", {})
    text = message.get("text", "").strip()

    if not text:
        return {"text": "Send a message like: `get deal Futurix AI`"}

    text_lower = text.lower()

    if text_lower.startswith("get deal"):
        deal_name = text[8:].strip()
        if not deal_name:
            return {"text": "❌ Please specify a company name"}

        result = get_deal(deal_name)

        if not result.get("found"):
            return {"text": result["message"]}

        d = result["deal"]
        return {
            "text": (
                f"📌 *{d['name']}*\n"
                f"Stage: {', '.join(d['status'])}\n"
                f"Category: {', '.join(d['category'])}\n"
                f"Founder: {d['founder']}\n"
                f"Funding Ask: {d['funding_ask']}"
            )
        }

    return {"text": "Try: `get deal Futurix AI`"}