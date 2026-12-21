"""
Akademetre API Client: Fruit and Vegetable Prices
=================================================

Downloads price data of the Turkish Ministry of Trade from the Akademetre API
(api.akademetre.com), either by product family (e.g. TOMATO) or by barcode,
for a range of dates, and saves it as one CSV file.

The API key is read from the environment variable AKADEMETRE_API_KEY, so that
it is never stored in the code:

    export AKADEMETRE_API_KEY="your-key"

Usage:
    python akademetre_client.py family  --start 2018-01-01 --end 2022-06-17 --step 7 --output data/by_family.csv
    python akademetre_client.py barcode --start 2021-05-01 --end 2021-05-31 --output data/by_barcode_2021_05.csv
    python akademetre_client.py barcode --last-days 7 --output data/last_week.csv
    python akademetre_client.py combine --pattern "data/by_barcode_*.csv" --output data/all_barcodes.csv
"""

import argparse
import glob
import os
import time
from datetime import date, timedelta

import pandas as pd
import requests

BASE_URL = "https://api.akademetre.com/api/data"

# Product families (Turkish names as used by the API). A trailing "/" is a separate family in the API.
FAMILIES = [
    "PATLICAN/", "PATLICAN", "MUZ/", "MUZ", "KARPUZ", "KARPUZ/", "KABAK/", "KABAK", "HAVUC/", "BIBER/",
    "BIBER", "SALATALIK/", "SALATALIK", "SARIMSAK/", "SARIMSAK", "FASULYE", "SEFTALI/", "SEFTALI", "UZUM",
    "LIMON", "LIMON/", "DOMATES", "DOMATES/", "ARMUT", "AYVA/", "LAHANA", "CILEK/", "ELMA", "ISPANAK/",
    "KARNABAHAR/", "KAVUN", "MANDALINA/", "NAR/", "PIRASA/", "PORTAKAL", "SOGAN", "MANTAR", "PATATES", "PATATES/",
]

BARCODES = [
    "2120350000005", "2124650000000", "2120520000002", "2121640000002", "2121700000003", "2121950000006",
    "2121920000005", "2120670000006", "2122890000002", "2050000559389", "2125160000009", "2120290000004",
    "2158020000000", "2120300000000", "2127700000005", "2120310000007", "2125150000002", "2120320000004",
    "2125550000008", "2120100000002", "2050002305359", "2120120000006", "10475072", "2127530000008", "3729",
    "2120970000003", "2120390000003", "2050002209725", "2121840000000", "2123750000002", "2121810000009",
    "2121150000004", "2125290000009", "2136630000009", "2124360000000", "2121290000001", "2153260000001",
    "2125690000005", "2120540000006", "2120530000009", "2110480000006", "2110640000006", "2119100000006",
    "2126040000003", "2124160000002", "2121510000002", "2122950000003", "2183470000003", "2123850000001",
    "2133570000007", "2167610000009", "2122390000007", "2050002099098", "2135600000001", "2121530000006",
    "2121540000003", "2167900000009", "10630570", "2122100000006", "2121380000003", "2122500000002",
    "2124900000002", "2128820000005", "2135780000006", "2121430000007", "2050002294110", "2128540000002",
    "2112210000003", "2121410000003", "2159430000000", "2111100000000", "2121350000002", "2121360000009",
    "2126540000008", "8690982100960", "8680853030502", "2120610000004", "8690982100977", "2120510000005",
    "8697412600052", "2121900000001", "2125520000007", "2121870000001", "2125210000003", "2121880000008",
    "2121890000005", "2175800000005", "2123450000005", "2122380000000", "2123600000008", "8697453690036",
    "2129540000009", "2129900000007", "2050002172609", "10581384", "2128550000009", "2132860000000",
    "2128990000003", "2132820000002", "2121090000003", "2121050000005", "8694769002454", "8707441600517",
    "2127010000009", "2120920000008", "8697054100385", "2120840000003", "8697880430908", "8691797001237",
    "2188660000009", "2050001285300", "2121000000000", "8697432651133", "2134020000004", "2115500000004",
    "2121020000004",
]


def api_key():
    key = os.environ.get("AKADEMETRE_API_KEY")
    if not key:
        raise SystemExit("Please set the environment variable AKADEMETRE_API_KEY")
    return key


def fetch(session, endpoint, params, retries=3):
    """Call one API endpoint and return the records as a list of dicts (empty if no data)."""
    for attempt in range(retries):
        try:
            response = session.get(f"{BASE_URL}/{endpoint}", params=params, timeout=30)
            response.raise_for_status()
            data = response.json() if response.text.strip() else []
            return data if isinstance(data, list) else [data]
        except (requests.RequestException, ValueError) as error:
            if attempt == retries - 1:
                print(f"  failed: {params} ({error})")
                return []
            time.sleep(2 ** attempt)


def date_range(start, end, step_days=1):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=step_days)


def download(kind, items, start, end, step_days):
    """Download all items for all dates and return one data frame."""
    endpoint, param = {"family": ("searchbyaile", "aile"), "barcode": ("SearchByBarkod", "barkod")}[kind]
    records = []
    with requests.Session() as session:
        session.headers["apiKey"] = api_key()
        for day in date_range(start, end, step_days):
            for item in items:
                rows = fetch(session, endpoint, {param: item, "tarih": day.isoformat()})
                for row in rows:
                    row.update({"query_item": item, "query_date": day.isoformat()})
                records.extend(rows)
            print(f"{day}: {len(records)} records so far")
    return pd.json_normalize(records)


def main():
    parser = argparse.ArgumentParser(description="Download price data from the Akademetre API")
    parser.add_argument("mode", choices=["family", "barcode", "combine"])
    parser.add_argument("--start", type=date.fromisoformat, help="First date (YYYY-MM-DD)")
    parser.add_argument("--end", type=date.fromisoformat, default=date.today(), help="Last date (YYYY-MM-DD)")
    parser.add_argument("--last-days", type=int, help="Use the last N days instead of --start")
    parser.add_argument("--step", type=int, default=1, help="Days between two requests (e.g. 7 = weekly)")
    parser.add_argument("--pattern", help="combine: files to combine, e.g. 'data/by_barcode_*.csv'")
    parser.add_argument("--output", required=True, help="CSV file to write")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)

    if args.mode == "combine":
        files = sorted(glob.glob(args.pattern))
        df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True).drop_duplicates()
        print(f"Combined {len(files)} files: {len(df)} rows")
    else:
        start = args.end - timedelta(days=args.last_days) if args.last_days else args.start
        if start is None:
            raise SystemExit("Please give --start or --last-days")
        items = FAMILIES if args.mode == "family" else BARCODES
        df = download(args.mode, items, start, args.end, args.step)

    df.to_csv(args.output, index=False)
    print(f"Saved {len(df)} rows to {args.output}")


if __name__ == "__main__":
    main()
