"""Lookup tables for carriers and airports.

These cover the carriers and airports used by the sample generator. When you
switch to the real BTS data, you can replace them with the full lookup files
from BTS (L_UNIQUE_CARRIERS) and OpenFlights (airports.dat).
"""
import pandas as pd

CARRIERS = {
    "AA": "American Airlines",
    "DL": "Delta Air Lines",
    "UA": "United Airlines",
    "WN": "Southwest Airlines",
    "B6": "JetBlue Airways",
    "AS": "Alaska Airlines",
    "NK": "Spirit Airlines",
    "F9": "Frontier Airlines",
    "G4": "Allegiant Air",
    "HA": "Hawaiian Airlines",
}

# code: (name, city, state, latitude, longitude)
AIRPORTS = {
    "ATL": ("Hartsfield-Jackson Atlanta Intl", "Atlanta", "GA", 33.6407, -84.4277),
    "DFW": ("Dallas/Fort Worth Intl", "Dallas-Fort Worth", "TX", 32.8998, -97.0403),
    "DEN": ("Denver Intl", "Denver", "CO", 39.8561, -104.6737),
    "ORD": ("Chicago O'Hare Intl", "Chicago", "IL", 41.9742, -87.9073),
    "LAX": ("Los Angeles Intl", "Los Angeles", "CA", 33.9416, -118.4085),
    "JFK": ("John F. Kennedy Intl", "New York", "NY", 40.6413, -73.7781),
    "LAS": ("Harry Reid Intl", "Las Vegas", "NV", 36.0840, -115.1537),
    "MCO": ("Orlando Intl", "Orlando", "FL", 28.4312, -81.3081),
    "MIA": ("Miami Intl", "Miami", "FL", 25.7959, -80.2870),
    "CLT": ("Charlotte Douglas Intl", "Charlotte", "NC", 35.2144, -80.9473),
    "SEA": ("Seattle-Tacoma Intl", "Seattle", "WA", 47.4502, -122.3088),
    "PHX": ("Phoenix Sky Harbor Intl", "Phoenix", "AZ", 33.4342, -112.0116),
    "EWR": ("Newark Liberty Intl", "Newark", "NJ", 40.6895, -74.1745),
    "SFO": ("San Francisco Intl", "San Francisco", "CA", 37.6213, -122.3790),
    "IAH": ("George Bush Intercontinental", "Houston", "TX", 29.9902, -95.3368),
    "BOS": ("Boston Logan Intl", "Boston", "MA", 42.3656, -71.0096),
    "FLL": ("Fort Lauderdale-Hollywood Intl", "Fort Lauderdale", "FL", 26.0742, -80.1506),
    "MSP": ("Minneapolis-St Paul Intl", "Minneapolis", "MN", 44.8848, -93.2223),
    "LGA": ("LaGuardia", "New York", "NY", 40.7769, -73.8740),
    "DTW": ("Detroit Metropolitan Wayne County", "Detroit", "MI", 42.2162, -83.3554),
}


def carriers_df() -> pd.DataFrame:
    return pd.DataFrame(
        [{"carrier": k, "carrier_name": v} for k, v in CARRIERS.items()]
    )


def airports_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"airport": k, "airport_name": n, "city": c, "state": s, "lat": la, "lon": lo}
            for k, (n, c, s, la, lo) in AIRPORTS.items()
        ]
    )
