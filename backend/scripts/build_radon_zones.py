"""Build data/radon_zones.json from the EPA radon zones spreadsheet.

    python scripts/build_radon_zones.py [path-or-url]

The default source is the EPA's own file:
https://www.epa.gov/sites/default/files/2020-03/radon_zones-spreadsheet.xls

Needs pandas and xlrd (pip install pandas xlrd). The script looks for a
column holding the county FIPS code (or state + county FIPS columns) and one
holding the zone, so small header changes in the EPA file don't break it.

The 2020 EPA file has no FIPS column, only names ("Autauga, AL" and
".Autauga County"). Then the script matches names against the Census 2020
county list (CENSUS_URL), adds Virginia independent cities ("VA-CITY" rows)
as "<name> city", and maps a few counties renamed or split since the EPA map
(ALIASES). It prints the rows it could not match. It prints the headers it
found, so check the output before committing.

Known gap: since 2022 the Census geocoder returns Connecticut planning
regions (09110-09190) instead of the 8 old counties, so Connecticut points
find no zone here.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import unicodedata
import urllib.request
from datetime import date

import pandas as pd

EPA_URL = "https://www.epa.gov/sites/default/files/2020-03/radon_zones-spreadsheet.xls"
CENSUS_URL = "https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt"
# Renamed or split since the EPA map. Old EPA name -> current FIPS codes.
ALIASES = {
    ("AK", "wadehampton"): ["02158"],                     # now Kusilvak Census Area
    ("AK", "princeofwalesouterketchikan"): ["02198"],     # now Prince of Wales-Hyder
    ("AK", "wrangellpetersburg"): ["02275", "02195"],     # split: Wrangell, Petersburg
    ("AK", "valdezcordova"): ["02063", "02066"],          # split: Chugach, Copper River
    ("AK", "skagwayhoonahangoon"): ["02230", "02105"],    # split: Skagway, Hoonah-Angoon
    ("SD", "shannon"): ["46102"],                         # now Oglala Lakota County
}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "radon_zones.json")


def _read(source: str) -> dict:
    if source.startswith("http"):
        return pd.read_excel(io.BytesIO(_fetch(source)), sheet_name=None, dtype=str)
    return pd.read_excel(source, sheet_name=None, dtype=str)


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "AuthenticAI radon zones build"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    s = s.strip().lstrip(".").strip()
    for suffix in (" county", " parish", " borough", " census area", " municipality",
                   " city and borough"):
        if s.endswith(suffix):
            s = s[: -len(suffix)]
    s = s.replace("saint ", "st ").replace("st. ", "st ").replace("ste. ", "ste ")
    return re.sub(r"[^a-z0-9]", "", s)


def census_index() -> dict:
    """(state abbreviation, normalized name) -> 5-digit FIPS."""
    df = pd.read_csv(io.BytesIO(_fetch(CENSUS_URL)), sep="|", dtype=str)
    index = {}
    for r in df.itertuples():
        index[(r.STATE, _norm(r.COUNTYNAME))] = r.STATEFP + r.COUNTYFP
    return index


def match_by_name(df, zone_col, index) -> dict:
    zones, missed = {}, []
    by_name = {}
    for (st, key), fips in index.items():
        by_name.setdefault(key, []).append(fips)
    for _, row in df.iterrows():
        zone = str(row[zone_col]).strip().split(".")[0]
        if zone not in ("1", "2", "3"):
            continue
        short = str(row.iloc[0])                       # "Autauga, AL"
        label = str(row.iloc[1])                       # ".Autauga County"
        state_col = str(row.iloc[2]) if len(row) > 2 else ""
        state = short.rsplit(",", 1)[-1].strip() if "," in short else ""
        name = short.rsplit(",", 1)[0] if "," in short else short
        if state_col.upper() == "VA-CITY":
            keys = [_norm(name + " city")]
        else:
            keys = [_norm(label), _norm(name)]
        fips_list = []
        for key in keys:
            if (state, key) in index:
                fips_list = [index[(state, key)]]
                break
            if (state, key) in ALIASES:
                fips_list = ALIASES[(state, key)]
                break
            if not state and len(by_name.get(key, [])) == 1:  # e.g. District of Columbia
                fips_list = by_name[key]
                break
        if not fips_list:
            missed.append(f"{short} ({label}) zone {zone}")
            continue
        for fips in fips_list:
            zones[fips] = int(zone)
    if missed:
        print(f"{len(missed)} rows not matched to a current county: {missed}")
    return zones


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
        if zone_col and not county_fips and len(cols) >= 3 and not zones:
            # No FIPS column: match county names against the Census list.
            print(f"sheet {name!r}: no FIPS column, matching names against {CENSUS_URL}")
            zones.update(match_by_name(df, zone_col, census_index()))
            continue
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
