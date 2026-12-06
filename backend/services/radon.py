"""US radon zone for a county, from the EPA Map of Radon Zones.

The EPA sorts every US county into one of three zones by predicted average
indoor radon level:

- Zone 1: above 4 pCi/L (highest potential)
- Zone 2: 2 to 4 pCi/L
- Zone 3: below 2 pCi/L

The zone table lives in data/radon_zones.json, built once from the EPA
spreadsheet by scripts/build_radon_zones.py. The EPA says any home in any
zone can have high radon, so the advice is always to test.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, Dict, Optional

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "radon_zones.json")

TEST_KIT_URL = "https://www.epa.gov/radon/find-radon-test-kit-or-measurement-and-mitigation-professional"
ZONE_MAP_URL = "https://www.epa.gov/radon/epa-map-radon-zones"

ZONES = {
    1: ("high", "Highest potential: predicted average indoor radon above 4 pCi/L."),
    2: ("moderate", "Moderate potential: predicted average indoor radon of 2 to 4 pCi/L."),
    3: ("low", "Low potential: predicted average indoor radon below 2 pCi/L."),
}
ADVICE = ("Radon has no smell or color, and any home can have high levels, whatever "
          "the zone. A test kit is the only way to know. The EPA recommends fixing "
          "a home at 4 pCi/L or above.")
US_ONLY = "EPA radon zones only cover the United States, so radon is not available for this location."


@lru_cache(maxsize=1)
def load_zones(path: str = DATA_FILE) -> Dict[str, int]:
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    zones = raw.get("zones", raw) if isinstance(raw, dict) else {}
    return {str(k).zfill(5): int(v) for k, v in zones.items() if str(v) in ("1", "2", "3")}


def build_radon(county: Optional[Dict[str, str]], in_us: Optional[bool],
                zones: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    if in_us is False:
        return {"available": False, "level": None, "note": US_ONLY, "coverage": "us_only"}
    if not county or not county.get("fips"):
        return {"available": False, "level": None,
                "note": "The county lookup did not respond. Try again in a few minutes."}

    zones = load_zones() if zones is None else zones
    zone = zones.get(str(county["fips"]).zfill(5))
    if zone is None:
        return {"available": False, "level": None,
                "note": "The EPA radon map has no zone for this county.",
                "county": county.get("name"), "test_kit_url": TEST_KIT_URL}

    level, meaning = ZONES[zone]
    return {
        "available": True,
        "level": level,
        "zone": zone,
        "meaning": meaning,
        "county": county.get("name"),
        "advice": ADVICE,
        "test_kit_url": TEST_KIT_URL,
        "zone_map_url": ZONE_MAP_URL,
        "source": "EPA Map of Radon Zones",
    }
