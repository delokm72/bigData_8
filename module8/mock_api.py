"""Local mock of the business metrics API (stdlib only).

Lets you test backfill/refresh without the real API: simulate new data,
invalid data (quality check) and auth failures. Not used by the workflow itself.

Usage:
    MOCK_LAST_DATE=2024-01-31 python3 module8/mock_api.py 8000

Env:
    DATA_API_TOKEN  expected bearer token (default: test-token)
    MOCK_LAST_DATE  last date the API "has"; raise it to simulate new data
    MOCK_BAD_DATA   set to 1 to make the newest record invalid (quality check test)
"""
import json
import os
import sys
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = os.getenv("DATA_API_TOKEN", "test-token")
START = date(2024, 1, 1)
LAST = date.fromisoformat(os.getenv("MOCK_LAST_DATE", "2024-01-31"))
BAD = os.getenv("MOCK_BAD_DATA") == "1"

FIELDS = {"daily_revenue": "revenue", "daily_orders": "orders_count"}


def build(name: str, since: date) -> list[dict]:
    records, day = [], max(START, since)
    while day <= LAST:
        i = (day - START).days
        value = round(10000 + i * 37.5, 2) if name == "daily_revenue" else 40 + i % 15
        records.append({"date": day.isoformat(), FIELDS[name]: value})
        day += timedelta(days=1)
    if BAD and records:
        records[-1][FIELDS[name]] = None
    return records


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            return self.reply(401, {"error": "unauthorized"})
        url = urlparse(self.path)
        name = url.path.rstrip("/").split("/")[-1]
        if name not in FIELDS:
            return self.reply(404, {"error": "unknown series"})
        query = parse_qs(url.query)
        raw = (query.get("since") or query.get("start_date") or [START.isoformat()])[0]
        try:
            since = date.fromisoformat(raw)
        except ValueError:
            return self.reply(400, {"error": "bad date"})
        self.reply(200, {"records": build(name, since)})

    def reply(self, code: int, body: dict):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
