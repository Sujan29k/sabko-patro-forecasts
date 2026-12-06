"""Refresh a static AstroLogics forecast feed. Run daily with Python 3.9+."""
import datetime as dt
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

SIGNS = set("aries taurus gemini cancer leo virgo libra scorpio sagittarius capricorn aquarius pisces".split())


def refresh(path, key, today):
    monday = today - dt.timedelta(days=today.weekday())
    starts = {"weekly": monday, "monthly": today.replace(day=1),
              "yearly": today.replace(month=1, day=1)}
    feed = json.loads(path.read_text()) if path.exists() else {}
    for period, start in starts.items():
        date = start.isoformat()
        if feed.get(period, {}).get("start") == date:
            continue
        query = urlencode({"period": period, "date": date, "lang": "en"})
        request = Request("https://api.astrologics.in/v1/horoscope?" + query,
                          headers={"Authorization": "Bearer " + key})
        with urlopen(request, timeout=20) as response:
            data = json.load(response)["data"]
        readings = {row["sign"]: row["reading"].strip() for row in data["signs"]
                    if row["period"] == period}
        if (data["period"] != period or data["date"] != date or
                readings.keys() != SIGNS or not all(readings.values())):
            raise ValueError(f"Incomplete {period} feed for {date}")
        feed[period] = {"start": date, "readings": readings}
        # Publish each complete period even if a subsequent request fails.
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
            json.dump(feed, tmp, ensure_ascii=False)
        os.chmod(tmp.name, 0o644)
        os.replace(tmp.name, path)


if __name__ == "__main__":
    refresh(Path(sys.argv[1]), os.environ["ASTROLOGICS_API_KEY"],
            dt.datetime.now(ZoneInfo("Asia/Kathmandu")).date())
