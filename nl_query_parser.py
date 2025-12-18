import re
import requests

API_BASE = "https://speciale-dealflow-api-818797870646.asia-south1.run.app"

# -------------------------
# INTENT PARSER (NO LLM)
# -------------------------

def parse_query(q: str) -> dict:
    q = q.lower().strip()

    # get deal intent
    match = re.search(
    r"(?:show|get|fetch)\s+(?:me\s+)?(?:details|info)?\s*(?:for\s+)?(.+)",
    q
)

    if match:
        deal_name = match.group(1).strip()
        return {
            "action": "get_deal",
            "deal_name": deal_name
        }

    raise ValueError("Could not understand query")


# -------------------------
# EXECUTOR
# -------------------------

def execute(intent: dict):
    if intent["action"] == "get_deal":
        r = requests.get(
            f"{API_BASE}/get_deal",
            params={"deal_name": intent["deal_name"]},
            timeout=15
        )
        return r.json()

    raise ValueError(f"Unknown action: {intent}")


# -------------------------
# ENTRY
# -------------------------

def handle_query(q: str):
    intent = parse_query(q)
    return execute(intent)


if __name__ == "__main__":
    print(handle_query("Show me details for Futurix AI"))