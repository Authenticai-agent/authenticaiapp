"""Build data/radon_zones.json from the EPA radon zones spreadsheet.

    python scripts/build_radon_zones.py [path-or-url]

The default source is the EPA's own file:
https://www.epa.gov/sites/default/files/2020-03/radon_zones-spreadsheet.xls

Needs pandas and xlrd (pip install pandas xlrd). The script looks for a
column holding the county FIPS code (or state + county FIPS columns) and one
holding the zone, so small header changes in the EPA file don't break it.
It prints the headers it found, so check the output before committing.
"""
from __future__ import annotations

import io
import json
import os
import sys
import urllib.request
from datetime import date

import pandas as pd

EPA_URL = "https://www.epa.gov/sites/default/files/2020-03/radon_zones-spreadsheet.xls"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "radon_zones.json")


def _read(source: str) -> dict:
    if source.startswith("http"):
        req = urllib.request.Request(source, headers={"User-Agent": "AuthenticAI radon zones build"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            blob = resp.read()
        return pd.read_excel(io.BytesIO(blob), sheet_name=None, dtype=str)
    return pd.read_excel(source, sheet_name=None, dtype=str)


def _find(columns, *needles, exclude=()):
    for col in columns:
        name = str(col).lower()
        if all(n in name for n in needles) and not any(x in name for x in exclude):
            return col
    return None


def build(source: str) -> dict:
    sheets = _read(source)
    zones = {}
    for name, df in sheets.items():
        cols = list(df.columns)
        if not (_find(cols, "zone") and _find(cols, "fips")):
            # Try a header lower down.
            for i in range(min(10, len(df))):
                row = [str(v) for v in df.iloc[i].tolist()]
                if any("zone" in v.lower() for v in row) and any("fips" in v.lower() for v in row):
                    df = df.iloc[i + 1:].copy()
                    df.columns = row
                    cols = row
                    break
        zone_col = _find(cols, "zone")
        full_fips = _find(cols, "fips", exclude=("state",)) if not _find(cols, "county", "fips") else None
        county_fips = _find(cols, "county", "fips") or full_fips
        state_fips = _find(cols, "state", "fips")
        print(f"sheet {name!r}: zone={zone_col!r} county_fips={county_fips!r} state_fips={state_fips!r}")
        if not zone_col or not county_fips:
            continue
        for _, row in df.iterrows():
            zone = str(row[zone_col]).strip().split(".")[0]
            if zone not in ("1", "2", "3"):
                continue
            fips = "".join(ch for ch in str(row[county_fips]) if ch.isdigit())
            if state_fips and len(fips) <= 3:
                st = "".join(ch for ch in str(row[state_fips]) if ch.isdigit())
                fips = st.zfill(2) + fips.zfill(3)
            if len(fips) < 4 or len(fips) > 5:
                continue
            zones[fips.zfill(5)] = int(zone)
    return zones


def main() -> None:
    source = sys.argv[1] if len(sys.argv) > 1 else EPA_URL
    zones = build(source)
    if len(zones) < 3000:
        sys.exit(f"Only {len(zones)} counties found; expected about 3,100. Check the headers above.")
    counts = {z: sum(1 for v in zones.values() if v == z) for z in (1, 2, 3)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({
            "source": EPA_URL,
            "built": date.today().isoformat(),
            "counties": len(zones),
            "zones": dict(sorted(zones.items())),
        }, f, separators=(",", ":"))
    print(f"Wrote {len(zones)} counties to {OUT}: zone counts {counts}")


if __name__ == "__main__":
    main()
