"""
fetch_data.py - Week 8: get data from an API and save it as DATA/raw.csv.

Run it:  python fetch_data.py
"""

from pathlib import Path

import pandas as pd
import requests

from app_model.records import COUNT_COLUMNS, valid_count

URL = "https://disease.sh/v3/covid-19/countries"
PARAMS = {}
RECORDS_KEY = None                # the key that holds the list of records (None if the reply is already a list)
RENAME = {}                       # ugly column name -> short column name

KEEP = ["country", "continent"] + COUNT_COLUMNS  # the columns you want, e.g. ["country", "continent", "cases"]

RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"

# ---- The functions ----------------------------------------------------------

def get_data(url, params):
    """Ask the API for data. Returns the JSON reply, or None if something went wrong."""
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()          # turns 404, 500 ... into an error
        return response.json()
    except (requests.RequestException, ValueError) as error:
        print("Could not get the data:", error)
        return None


def make_table(data, records_key):
    """Turn the JSON reply into a pandas table."""
    records = data[records_key] if records_key else data
    return pd.json_normalize(records, sep="_")      # nested {"a": {"b": 1}} becomes column a_b


def tidy_data(df):
    """Rename, keep and clean the columns."""
    df = df.rename(columns=RENAME)
    missing = [column for column in KEEP if column not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    df = df[KEEP].copy()
    df = df.dropna(subset=["cases", "continent"])  # drop any row that is empty in these columns
    for column in COUNT_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df = df.dropna()
    df = df[df["country"].astype(str).str.strip() != ""]
    df = df[df["continent"].astype(str).str.strip() != ""]
    for column in COUNT_COLUMNS:
        df = df.loc[df[column].map(valid_count)]
    if df.empty:
        raise ValueError("No valid records found.")
    return df


def save_data(df, path):
    """Save the table as a CSV file."""
    path.parent.mkdir(exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} rows to {path}")


if __name__ == "__main__":
    data = get_data(URL, PARAMS)
    if data is not None:
        try:
            table = make_table(data, RECORDS_KEY)
            table = tidy_data(table)
        except (ValueError, KeyError, TypeError) as error:
            raise SystemExit(f"Invalid API data: {error}") from error
        print(table.head())
        save_data(table, RAW_FILE)
