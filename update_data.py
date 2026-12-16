#!/usr/bin/env python3
"""Fetch top-five-league data and write a public data.json.

The football-data.org token is read only from the FOOTBALL_DATA_TOKEN
environment variable (a GitHub Actions secret). It is never written to disk.
Botola Pro is preserved from the existing data.json manual section.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API_BASE = "https://api.football-data.org/v4"
COMPETITIONS = {
    "PL": "Premier League",
    "PD": "La Liga",
    "SA": "Serie A",
    "BL1": "Bundesliga",
    "FL1": "Ligue 1",
}
OUTPUT = Path(__file__).with_name("data.json")


def load_existing():
    if OUTPUT.exists():
        try:
            return json.loads(OUTPUT.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def api_get(path, token):
    request = urllib.request.Request(
        API_BASE + path,
        headers={
            "X-Auth-Token": token,
            "Accept": "application/json",
            "User-Agent": "PatrickFootballSite/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            remaining = response.headers.get("X-RequestsAvailable")
            reset = response.headers.get("X-RequestCounter-Reset")
            print(f"GET {path} -> {response.status}; remaining={remaining}; reset={reset}s")
            # Respect the free-plan throttling headers.
            try:
                if remaining is not None and int(remaining) <= 1 and reset:
                    wait = min(max(int(reset), 1), 65)
                    print(f"Throttling: waiting {wait}s before the next request")
                    time.sleep(wait)
            except ValueError:
                pass
            return payload
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        print(f"GET {path} failed: HTTP {exc.code} {body}", file=sys.stderr)
        if exc.code == 429:
            reset = exc.headers.get("X-RequestCounter-Reset")
            print(f"Rate limited; reset header={reset}", file=sys.stderr)
        return None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"GET {path} failed: {exc}", file=sys.stderr)
        return None


def main():
    token = os.environ.get("FOOTBALL_DATA_TOKEN", "").strip()
    if not token:
        print("FOOTBALL_DATA_TOKEN secret is missing", file=sys.stderr)
        return 1

    existing = load_existing()
    existing_leagues = {
        league.get("code"): league
        for league in existing.get("leagues", [])
        if isinstance(league, dict)
    }

    today = datetime.now(timezone.utc).date()
    date_from = (today - timedelta(days=2)).isoformat()
    date_to = (today + timedelta(days=7)).isoformat()
    query = urllib.parse.urlencode({"dateFrom": date_from, "dateTo": date_to})

    # Standings change slowly. Refresh them roughly every six hours, or when
    # no standings have been saved yet. This keeps each normal run to five
    # match requests, safely below the free limit of ten per minute.
    now = datetime.now(timezone.utc)
    refresh_standings = now.hour % 6 == 0 and now.minute < 30

    leagues = []
    successful = 0
    for code, name in COMPETITIONS.items():
        previous = existing_leagues.get(code, {})
        matches_payload = api_get(f"/competitions/{code}/matches?{query}", token)
        if matches_payload is not None:
            successful += 1
            matches = matches_payload.get("matches", [])
        else:
            matches = previous.get("matches", [])

        standings = previous.get("standings", [])
        if refresh_standings or not standings:
            standings_payload = api_get(f"/competitions/{code}/standings", token)
            if standings_payload is not None:
                standings = standings_payload.get("standings", [])

        leagues.append(
            {
                "code": code,
                "name": name,
                "matches": matches,
                "standings": standings,
            }
        )

    if successful == 0 and existing:
        print("All API requests failed; keeping the previous data.json", file=sys.stderr)
        return 1

    output = {
        "updatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "timezone": "Africa/Casablanca",
        "attribution": "Football data provided by the Football-Data.org API",
        "leagues": leagues,
        # Manual Botola section. Edit this in data.json; this script preserves it.
        "botola": existing.get(
            "botola",
            {"code": "BOTOLA", "name": "Botola Pro", "matches": [], "standings": []},
        ),
    }
    OUTPUT.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {OUTPUT} with {successful}/{len(COMPETITIONS)} league updates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
