"""Fetch site stats from the GoatCounter API and save them to stats/stats.json.

Runs from the GitHub Action in .github/workflows/stats.yml.
Needs two environment variables:
  GOATCOUNTER_CODE   your GoatCounter code, e.g. "kieranmckenna"
  GOATCOUNTER_TOKEN  an API key with permission to read statistics (stored as a repo secret)
"""

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

DAYS = 30
OUTPUT = Path(__file__).resolve().parent.parent / "stats" / "stats.json"

CODE = os.environ["GOATCOUNTER_CODE"]
TOKEN = os.environ["GOATCOUNTER_TOKEN"]
BASE = f"https://{CODE}.goatcounter.com/api/v0"


def get(endpoint, **params):
    """Call one API endpoint and return the decoded JSON."""
    url = f"{BASE}{endpoint}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    time.sleep(0.3)  # stay under the 4 requests/second rate limit
    return data


def top_list(page, start, end, limit=10):
    """Return [{name, count}] for browsers, systems, locations, toprefs, etc."""
    data = get(f"/stats/{page}", start=start, end=end, limit=limit)
    return [
        {"name": item.get("name") or "(unknown)", "count": item.get("count", 0)}
        for item in data.get("stats", [])
    ]


def daily_totals(hits, days):
    """Add up visitors per day across all pages, filling in days with no visits."""
    totals = {day: 0 for day in days}
    for page in hits:
        for stat in page.get("stats", []):
            day = stat.get("day")
            if day in totals:
                totals[day] += stat.get("daily", 0)
    return [{"day": day, "count": count} for day, count in totals.items()]


def main():
    now = datetime.now(timezone.utc)
    first_day = (now - timedelta(days=DAYS - 1)).date()
    days = [(first_day + timedelta(days=i)).isoformat() for i in range(DAYS)]
    start = f"{first_day.isoformat()}T00:00:00Z"
    end = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    total = get("/stats/total", start=start, end=end)
    hits = get("/stats/hits", start=start, end=end, group="day", limit=100)
    pages = hits.get("hits", [])

    stats = {
        "generated_at": end,
        "range_days": DAYS,
        "visitors": total.get("total", 0),
        "daily": daily_totals(pages, days),
        "pages": sorted(
            ({"name": p.get("path", ""), "title": p.get("title", ""), "count": p.get("count", 0)}
             for p in pages if not p.get("event")),
            key=lambda p: p["count"], reverse=True,
        )[:10],
        "referrers": top_list("toprefs", start, end),
        "locations": top_list("locations", start, end),
        "browsers": top_list("browsers", start, end, limit=5),
        "systems": top_list("systems", start, end, limit=5),
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(stats, indent=2) + "\n")
    print(f"Saved {OUTPUT} ({stats['visitors']} visitors in the last {DAYS} days)")


if __name__ == "__main__":
    main()
