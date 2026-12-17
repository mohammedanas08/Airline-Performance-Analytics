"""Clean raw BTS flight CSVs and add analysis features.

Reads every CSV in data/raw/, writes:
    data/processed/flights_clean.parquet   (for Python / SQL)
    data/processed/flights_clean.csv       (for Power BI / Tableau)

Usage:
    python src/clean.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from lookups import airports_df, carriers_df

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

DELAY_CAUSES = ["carrier_delay", "weather_delay", "nas_delay",
                "security_delay", "late_aircraft_delay"]
CANCELLATION_REASONS = {"A": "Carrier", "B": "Weather", "C": "National Air System", "D": "Security"}
SEASONS = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
           6: "Summer", 7: "Summer", 8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall"}
ON_TIME_THRESHOLD = 15  # minutes, the US DOT definition


def load_raw(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    files = sorted(raw_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(
            f"No CSV files in {raw_dir}. Run `python src/generate_sample_data.py` "
            "or download BTS data (see README.md)."
        )
    frames = [pd.read_csv(f, low_memory=False) for f in files]
    df = pd.concat(frames, ignore_index=True)
    # BTS downloads sometimes end with an empty "Unnamed" column
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    print(f"Loaded {len(df):,} rows from {len(files)} file(s)")
    return df


def hhmm_to_hour(series: pd.Series) -> pd.Series:
    """BTS times are HHMM numbers (e.g. 1435 = 14:35, 2400 = midnight)."""
    hour = (series // 100) % 24
    return hour.astype("Int64")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns={"op_unique_carrier": "carrier", "fl_date": "flight_date"})

    # 1. Fix text values and types
    for col in ["carrier", "origin", "dest"]:
        df[col] = df[col].astype(str).str.strip().str.upper()
    df["flight_date"] = pd.to_datetime(df["flight_date"].astype(str).str[:10], errors="coerce")
    df["cancelled"] = df["cancelled"].fillna(0).astype(int)
    df["diverted"] = df["diverted"].fillna(0).astype(int)

    # 2. Remove duplicates and rows with no usable date
    before = len(df)
    df = df.drop_duplicates()
    df = df.dropna(subset=["flight_date"])
    print(f"Removed {before - len(df):,} duplicate/invalid rows")

    # 3. Missing values: delay causes are blank when the flight was not delayed -> 0
    df[DELAY_CAUSES] = df[DELAY_CAUSES].fillna(0)

    # 4. Features
    df["year"] = df["flight_date"].dt.year
    df["month"] = df["flight_date"].dt.month
    df["month_name"] = df["flight_date"].dt.strftime("%b")
    df["weekday"] = df["flight_date"].dt.day_of_week          # 0 = Monday
    df["weekday_name"] = df["flight_date"].dt.day_name()
    df["season"] = df["month"].map(SEASONS)
    df["dep_hour"] = hhmm_to_hour(df["crs_dep_time"])
    df["time_of_day"] = pd.cut(
        df["dep_hour"].astype(float), bins=[-1, 5, 11, 17, 23],
        labels=["Night", "Morning", "Afternoon", "Evening"],
    )
    df["route"] = df["origin"] + "-" + df["dest"]
    df["operated"] = ((df["cancelled"] == 0) & (df["diverted"] == 0)).astype(int)
    # is_delayed is only defined for flights that actually arrived
    df["is_delayed"] = np.where(
        df["operated"] == 1, (df["arr_delay"] > ON_TIME_THRESHOLD).astype(float), np.nan
    )
    df["total_cause_delay"] = df[DELAY_CAUSES].sum(axis=1)
    df["cancellation_reason"] = df["cancellation_code"].map(CANCELLATION_REASONS)
    df["distance_group"] = pd.cut(
        df["distance"], bins=[0, 500, 1000, 1500, 2500, 6000],
        labels=["<500", "500-999", "1000-1499", "1500-2499", "2500+"],
    )

    # 5. Add readable names from the lookup tables
    df = df.merge(carriers_df(), on="carrier", how="left")
    airports = airports_df()
    df = df.merge(
        airports.add_prefix("origin_").rename(columns={"origin_airport": "origin"}),
        on="origin", how="left",
    )
    df = df.merge(
        airports[["airport", "city", "lat", "lon"]].add_prefix("dest_")
        .rename(columns={"dest_airport": "dest"}),
        on="dest", how="left",
    )

    unknown = df["carrier_name"].isna().mean()
    if unknown > 0:
        print(f"Note: {unknown:.1%} of rows have a carrier missing from lookups.py")
    return df


def quality_report(df: pd.DataFrame) -> None:
    print("\n--- Data quality summary ---")
    print(f"Rows: {len(df):,}   Date range: {df['flight_date'].min():%Y-%m-%d} "
          f"to {df['flight_date'].max():%Y-%m-%d}")
    print(f"Carriers: {df['carrier'].nunique()}   Airports: {df['origin'].nunique()}")
    print(f"Cancelled: {df['cancelled'].mean():.2%}   Diverted: {df['diverted'].mean():.2%}")
    print(f"On-time performance: {1 - df['is_delayed'].mean():.2%}")


def main():
    df = clean(load_raw())
    quality_report(df)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED_DIR / "flights_clean.parquet", index=False)
    df.to_csv(PROCESSED_DIR / "flights_clean.csv", index=False)
    print(f"\nSaved clean data to {PROCESSED_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
