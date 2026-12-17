"""Generate a synthetic flight dataset in the BTS On-Time Performance format.

The numbers are made up, but they follow realistic patterns (evening delays,
summer and December peaks, busy hubs, winter weather cancellations) so the
analysis has something to find. Replace with real BTS data for your final
project; see README.md.

Usage:
    python src/generate_sample_data.py [--rows 200000] [--year 2025]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from lookups import AIRPORTS, CARRIERS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "sample_flights.csv"

# Base probability of a 15+ min arrival delay per carrier
CARRIER_DELAY_P = {
    "AA": 0.14, "DL": 0.08, "UA": 0.13, "WN": 0.15, "B6": 0.20,
    "AS": 0.09, "NK": 0.18, "F9": 0.21, "G4": 0.19, "HA": 0.05,
}
CARRIER_SHARE = {
    "AA": 0.17, "DL": 0.17, "UA": 0.14, "WN": 0.18, "B6": 0.06,
    "AS": 0.06, "NK": 0.06, "F9": 0.05, "G4": 0.04, "HA": 0.02,
}
# Extra delay probability at congested airports
AIRPORT_CONGESTION = {
    "EWR": 0.08, "JFK": 0.06, "LGA": 0.06, "ORD": 0.05, "SFO": 0.04,
    "BOS": 0.03, "MIA": 0.03, "FLL": 0.03, "DEN": 0.02, "ATL": 0.01,
}
MONTH_EFFECT = {1: 0.02, 2: 0.02, 3: 0.0, 4: -0.01, 5: 0.01, 6: 0.06,
                7: 0.07, 8: 0.03, 9: -0.04, 10: -0.03, 11: -0.02, 12: 0.05}
WINTER_SNOW = {"ORD", "DEN", "MSP", "DTW", "BOS", "EWR", "JFK", "LGA"}


def haversine_miles(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * np.arcsin(np.sqrt(a))


def to_hhmm(minutes: np.ndarray) -> np.ndarray:
    """Minutes after midnight -> HHMM integer (BTS style, 1..2400)."""
    m = np.mod(np.round(minutes), 1440).astype(int)
    hhmm = (m // 60) * 100 + (m % 60)
    return np.where(hhmm == 0, 2400, hhmm)


def generate(rows: int, year: int, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    codes = list(AIRPORTS)
    # Bigger hubs get more traffic (the order in AIRPORTS is roughly by size)
    w = np.linspace(2.0, 0.8, len(codes))
    w /= w.sum()

    share = np.array(list(CARRIER_SHARE.values()))
    carrier = rng.choice(list(CARRIER_SHARE), size=rows, p=share / share.sum())
    origin = rng.choice(codes, size=rows, p=w)
    dest = rng.choice(codes, size=rows, p=w)
    same = origin == dest
    while same.any():
        dest[same] = rng.choice(codes, size=same.sum(), p=w)
        same = origin == dest

    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    fl_date = rng.choice(days, size=rows)
    fl_date = pd.to_datetime(fl_date)
    month = fl_date.month.to_numpy()
    weekday = fl_date.day_of_week.to_numpy()

    # Scheduled departure: banks between 05:30 and 23:00
    crs_dep_min = rng.uniform(330, 1380, size=rows)
    dep_hour = (crs_dep_min // 60).astype(int)

    lat = {k: v[3] for k, v in AIRPORTS.items()}
    lon = {k: v[4] for k, v in AIRPORTS.items()}
    distance = haversine_miles(
        np.vectorize(lat.get)(origin), np.vectorize(lon.get)(origin),
        np.vectorize(lat.get)(dest), np.vectorize(lon.get)(dest),
    ).round()
    block_min = distance / 7.8 + 35
    crs_arr_min = crs_dep_min + block_min

    # Probability of a 15+ minute delay
    p = (
        np.vectorize(CARRIER_DELAY_P.get)(carrier)
        + np.vectorize(lambda a: AIRPORT_CONGESTION.get(a, 0.0))(origin)
        + 0.5 * np.vectorize(lambda a: AIRPORT_CONGESTION.get(a, 0.0))(dest)
        + np.vectorize(MONTH_EFFECT.get)(month)
        + np.clip((dep_hour - 7) * 0.012, -0.03, 0.15)   # delays build up during the day
        + np.where(np.isin(weekday, [3, 4, 6]), 0.02, 0.0)  # Thu, Fri, Sun busier
        + np.where(weekday == 5, -0.03, 0.0)                # Saturday quieter
    )
    p = np.clip(p, 0.02, 0.85)
    delayed = rng.random(rows) < p

    # Arrival delay: on-time flights cluster around -5 min; delayed ones have a long tail
    arr_delay = np.where(
        delayed,
        15 + rng.gamma(shape=1.2, scale=38, size=rows),
        rng.normal(-6, 8, size=rows).clip(-40, 14),
    )
    dep_delay = np.where(
        delayed,
        arr_delay + rng.normal(-3, 6, size=rows),
        rng.normal(-2, 5, size=rows).clip(-20, 14),
    )

    # Cancellations (more in winter at snowy airports) and diversions
    winter = np.isin(month, [12, 1, 2])
    snow = np.isin(origin, list(WINTER_SNOW)) | np.isin(dest, list(WINTER_SNOW))
    p_cancel = 0.012 + np.where(winter & snow, 0.025, 0.0) + np.where(month == 7, 0.006, 0.0)
    cancelled = rng.random(rows) < p_cancel
    diverted = (~cancelled) & (rng.random(rows) < 0.0025)
    cancel_code = np.where(
        cancelled,
        np.where(winter & snow, rng.choice(["A", "B", "C"], rows, p=[0.25, 0.6, 0.15]),
                 rng.choice(["A", "B", "C", "D"], rows, p=[0.45, 0.25, 0.29, 0.01])),
        None,
    )

    # Split delay minutes into causes (BTS reports these only when ARR_DELAY >= 15)
    late_share = np.clip(0.25 + (dep_hour - 6) * 0.025, 0.2, 0.6)
    weather_share = np.where(winter & snow, 0.15, 0.04)
    shares = np.column_stack([
        rng.uniform(0.2, 0.45, rows),       # carrier
        weather_share * rng.uniform(0.5, 1.5, rows),
        rng.uniform(0.1, 0.3, rows),        # NAS
        np.full(rows, 0.003),               # security
        late_share * rng.uniform(0.7, 1.3, rows),
    ])
    shares /= shares.sum(axis=1, keepdims=True)
    has_cause = (~cancelled) & (~diverted) & (arr_delay >= 15)
    causes = np.where(has_cause[:, None], np.round(shares * arr_delay[:, None]), np.nan)

    df = pd.DataFrame({
        "FL_DATE": fl_date.strftime("%Y-%m-%d"),
        "OP_UNIQUE_CARRIER": carrier,
        "ORIGIN": origin,
        "DEST": dest,
        "CRS_DEP_TIME": to_hhmm(crs_dep_min),
        "DEP_TIME": to_hhmm(crs_dep_min + dep_delay).astype(float),
        "DEP_DELAY": np.round(dep_delay),
        "CRS_ARR_TIME": to_hhmm(crs_arr_min),
        "ARR_TIME": to_hhmm(crs_arr_min + arr_delay).astype(float),
        "ARR_DELAY": np.round(arr_delay),
        "CANCELLED": cancelled.astype(float),
        "CANCELLATION_CODE": cancel_code,
        "DIVERTED": diverted.astype(float),
        "DISTANCE": distance,
        "CARRIER_DELAY": causes[:, 0],
        "WEATHER_DELAY": causes[:, 1],
        "NAS_DELAY": causes[:, 2],
        "SECURITY_DELAY": causes[:, 3],
        "LATE_AIRCRAFT_DELAY": causes[:, 4],
    })

    # Cancelled flights never departed or arrived; diverted ones never arrived at DEST
    df.loc[cancelled, ["DEP_TIME", "DEP_DELAY", "ARR_TIME", "ARR_DELAY"]] = np.nan
    df.loc[diverted, ["ARR_TIME", "ARR_DELAY"]] = np.nan

    # Add a little real-world mess for the cleaning step to handle
    dupes = df.sample(frac=0.002, random_state=seed)
    df = pd.concat([df, dupes], ignore_index=True)
    df.loc[df.sample(frac=0.001, random_state=seed + 1).index, "OP_UNIQUE_CARRIER"] = " dl "

    return df.sort_values(["FL_DATE", "CRS_DEP_TIME"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", type=int, default=200_000)
    parser.add_argument("--year", type=int, default=2025)
    args = parser.parse_args()

    df = generate(args.rows, args.year)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df):,} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
