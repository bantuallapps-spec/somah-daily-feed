#!/usr/bin/env python3
"""Fetch and validate SOMAH's twelve daily horoscope references.

No birth dates, names, locations, answers or user identifiers are sent.
Only the sign, publication date and language are requested.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
FEED_PATH = ROOT / "somah-daily.json"
STATUS_PATH = ROOT / "somah-status.json"
SIGNS = [
    "aries", "taurus", "gemini", "cancer", "leo", "virgo",
    "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
]
API = "https://api.astroway.info/v1/public/horoscope/daily"


def write_output(**values: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            safe = str(value).replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
            handle.write(f"{key}={safe}\n")


def load_status() -> dict:
    try:
        return json.loads(STATUS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"status": "unknown"}


def request_sign(sign: str, date: str) -> tuple[str, str]:
    query = urllib.parse.urlencode({"sign": sign, "date": date, "lang": "es"})
    request = urllib.request.Request(
        f"{API}?{query}",
        headers={
            "Accept": "application/json",
            "Accept-Language": "es",
            "User-Agent": "SOMAH-Daily-Feed/1.0 (+https://github.com/bantuallapps-spec/somah-daily-feed)",
        },
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {sign}")
        payload = json.loads(response.read().decode("utf-8"))

    if payload.get("ok") is not True:
        raise RuntimeError(f"Provider rejected {sign}: {payload.get('error', 'unknown error')}")
    data = payload.get("data") or {}
    if data.get("period") != "daily":
        raise RuntimeError(f"Unexpected period for {sign}")
    if str(data.get("sign", "")).lower() != sign:
        raise RuntimeError(f"Sign mismatch for {sign}")
    if data.get("date") != date:
        raise RuntimeError(f"Date mismatch for {sign}: {data.get('date')}")
    if data.get("language") != "es":
        raise RuntimeError(f"Spanish text unavailable for {sign}: {data.get('language')}")

    fallback = payload.get("fallback")
    if fallback and (fallback.get("textDate") != date or fallback.get("textLanguage") != "es"):
        raise RuntimeError(f"Provider returned stale fallback text for {sign}")

    text = data.get("horoscope")
    if not isinstance(text, str) or len(text.strip()) < 45:
        raise RuntimeError(f"Empty or unusually short horoscope for {sign}")
    return text.strip(), str(payload.get("_footer") or "Powered by AstroWay API")


def main() -> int:
    date = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date().isoformat()
    previous = load_status()
    was_failed = previous.get("status") == "failed"
    signs: dict[str, dict[str, str]] = {}
    attribution = "Powered by AstroWay API"

    try:
        for index, sign in enumerate(SIGNS):
            text, attribution = request_sign(sign, date)
            signs[sign] = {"date": date, "language": "es", "text": text}
            if index < len(SIGNS) - 1:
                time.sleep(1.1)  # Stay comfortably below the public per-IP rate limit.

        if len(signs) != 12 or set(signs) != set(SIGNS):
            raise RuntimeError("The daily feed does not contain all twelve signs")

        feed = {
            "version": 1,
            "date": date,
            "timezone": "America/Argentina/Buenos_Aires",
            "language": "es",
            "source": {
                "name": "AstroWay API",
                "url": "https://api.astroway.info/",
                "attribution": attribution,
            },
            "signs": signs,
        }
        tmp = FEED_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(feed, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        tmp.replace(FEED_PATH)  # Atomic replacement only after all twelve signs pass validation.

        STATUS_PATH.write_text(json.dumps({
            "status": "ok",
            "date": date,
            "lastSuccess": datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds"),
            "consecutiveFailures": 0,
        }, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        write_output(ok="true", recovered="true" if was_failed else "false", date=date, error="")
        print(f"SOMAH daily feed updated successfully for {date}: 12/12 signs.")
        return 0

    except Exception as exc:  # Preserve the previous valid feed and record only a short operational status.
        message = f"{type(exc).__name__}: {str(exc)[:350]}"
        failures = int(previous.get("consecutiveFailures") or 0) + 1
        STATUS_PATH.write_text(json.dumps({
            "status": "failed",
            "date": date,
            "lastSuccess": previous.get("lastSuccess"),
            "lastFailure": datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds"),
            "consecutiveFailures": failures,
            "error": message,
        }, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        write_output(ok="false", recovered="false", date=date, error=message)
        print(f"SOMAH daily feed update failed; previous valid feed preserved. {message}", file=sys.stderr)
        return 0  # Let the workflow save status and send the alert before marking the run failed.


if __name__ == "__main__":
    raise SystemExit(main())
