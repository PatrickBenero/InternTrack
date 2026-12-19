import logging
import re
from dataclasses import dataclass

import requests
from django.conf import settings

from notifications.cache_utils import safe_cache_get, safe_cache_set

logger = logging.getLogger("interntrack.external")

COUNTRY_RE = re.compile(r"^[A-Z]{2}$")


@dataclass
class HolidayResult:
    ok: bool
    holidays: list
    error: str = ""
    notice: str = ""


def _empty_notice(country, year):
    return f"No public holiday data is available from the holiday service for {country} in {year}."


def fetch_holidays(year, country):
    country = (country or "").strip().upper()
    if not COUNTRY_RE.fullmatch(country):
        return HolidayResult(False, [], "Country must be a two-letter code such as IN.")
    try:
        year = int(year)
    except (TypeError, ValueError):
        return HolidayResult(False, [], "Year must be a number.")
    if year < 2000 or year > 2100:
        return HolidayResult(False, [], "Year must be between 2000 and 2100.")

    cache_key = f"holidays:{country}:{year}"
    cached = safe_cache_get(cache_key)
    if cached is not None:
        notice = _empty_notice(country, year) if not cached else ""
        return HolidayResult(True, cached, notice=notice)

    url = f"{settings.HOLIDAY_API_BASE.rstrip('/')}/PublicHolidays/{year}/{country}"
    try:
        response = requests.get(url, timeout=5)
    except requests.Timeout:
        logger.error("Holiday API timed out for %s %s", country, year)
        return HolidayResult(False, [], "The holiday service timed out.")
    except requests.RequestException:
        logger.exception("Holiday API request failed for %s %s", country, year)
        return HolidayResult(False, [], "The holiday service is unavailable.")

    if response.status_code == 204:
        logger.info("Holiday API returned no content (204) for %s %s", country, year)
        safe_cache_set(cache_key, [], 60 * 60 * 6)
        return HolidayResult(True, [], notice=_empty_notice(country, year))

    if response.status_code != 200:
        logger.error("Holiday API status %s for %s", response.status_code, url)
        return HolidayResult(False, [], f"The holiday service returned status {response.status_code}.")
    try:
        payload = response.json()
    except ValueError:
        logger.error("Holiday API returned invalid JSON for %s", url)
        return HolidayResult(False, [], "The holiday service returned an invalid response.")
    if not isinstance(payload, list):
        logger.error("Holiday API payload was not a list for %s", url)
        return HolidayResult(False, [], "The holiday service returned an unexpected response.")

    holidays = []
    for item in payload:
        if not isinstance(item, dict) or "date" not in item:
            continue
        holidays.append(
            {
                "date": item.get("date"),
                "local_name": item.get("localName") or item.get("name") or "",
                "name": item.get("name") or "",
            }
        )
    safe_cache_set(cache_key, holidays, 60 * 60 * 6)
    return HolidayResult(True, holidays)
