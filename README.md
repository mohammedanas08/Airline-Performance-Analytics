# ✈️ Airline Performance Analytics

An end-to-end data analytics project on US flight on-time performance. It covers data
cleaning in Python, KPI analysis in SQL, exploratory analysis, a delay-prediction model and a
4-page **Power BI dashboard**.

![Executive Overview](reports/dashboard/1_executive_overview.png)

> **About the data:** the repo ships with a generator that creates 200,000 **synthetic** flights
> in the exact format of the US Bureau of Transportation Statistics (BTS) dataset, so everything
> runs right after cloning. The numbers below come from that sample. Swap in real BTS data
> (see [Using real data](#using-real-data)) to produce real findings.

---

## Business questions
1. Which airlines and airports have the most delays and cancellations?
2. What causes delays: the carrier, weather, air traffic control or late-arriving aircraft?
3. How do delays vary by hour, weekday, month and season?
4. Which routes are the least reliable?
5. Can we predict whether a flight will arrive more than 15 minutes late?

## Key findings (sample data)
| | Finding |
|---|---|
| 📊 **Overall** | 200,000 flights · **73.8% on time** · 11.5 min average arrival delay · 1.6% cancelled |
| 🏆 **Airlines** | Hawaiian is the most punctual (82.6%), Frontier the least (66.5%): a 16-point gap |
| 🔗 **Delay causes** | **Late-arriving aircraft cause 44%** of all delay minutes, so one late flight cascades into the next |
| 🌆 **Time of day** | Flights after 6 PM are **72% more likely to be late** than 6–9 AM flights (32.7% vs 19.0%) |
| 📅 **Seasonality** | June, July and December have the lowest on-time rates; Jan, Feb and Dec have the most cancellations |
| 🏙️ **Airports** | The New York area hubs are the least reliable: EWR (68.4%), JFK (69.8%), LGA (70.7%) |
| 🛣️ **Routes** | The worst routes all touch EWR/LGA/JFK; EWR→JFK is on time only 63.2% of the time |
| 🤖 **Model** | Schedule-only features reach ROC-AUC **0.63**. Delays depend on things not in the schedule (weather, operations) |

**Recommendations:** add buffer time on aircraft rotations late in the day, schedule
important routes in the morning, and give extra ground-operations capacity to the NY-area hubs
in summer and December.

---

## Dashboard (Power BI)
| Executive Overview | Airline Comparison |
|---|---|
| ![](reports/dashboard/1_executive_overview.png) | ![](reports/dashboard/2_airline_comparison.png) |
| **Airports & Routes** | **Time Patterns** |
| ![](reports/dashboard/3_airports_routes.png) | ![](reports/dashboard/4_time_patterns.png) |

- **Executive Overview:** KPI cards, monthly on-time and cancellation trends, airline ranking, insight cards whose text updates with the filters
- **Airline Comparison:** scorecard with data bars, delay-cause mix per airline, delay vs cancellation scatter
- **Airports & Routes:** airport traffic vs delay rate, airport ranking, least reliable routes, cancellation reasons
- **Time Patterns:** weekday × hour heatmap, delay rate by hour, monthly trend, season
- Date, airline, airport and season slicers at the top of every page, set up as sync groups

The dashboard is saved as a **Power BI Project** (`.pbip`), a text-based format that shows
readable diffs in Git. It contains a star-schema model (`Flights` fact table, `Dates` table)
and about 35 DAX measures, including time intelligence (month-over-month change), `RANKX`
rankings and dynamic text.

---

## Tech stack
**Python** (pandas, NumPy, scikit-learn, matplotlib, seaborn, Plotly) · **SQL** (DuckDB, using window functions and CTEs) ·
**Power BI** (DAX, Power Query M, TMDL/PBIR) · **Jupyter**

## Project structure
```
airline-analytics/
├── data/
│   ├── raw/                     # raw CSVs (generated or downloaded; git-ignored)
│   └── processed/               # cleaned CSV/parquet + DuckDB database (git-ignored)
├── src/
│   ├── generate_sample_data.py  # synthetic flights in BTS format
│   ├── clean.py                 # cleaning + feature engineering
│   ├── lookups.py               # carrier and airport reference tables
│   └── run_sql.py               # loads DuckDB and runs the SQL KPI queries
├── sql/queries.sql              # 10 KPI queries (DuckDB / PostgreSQL compatible)
├── notebooks/
│   ├── 01_cleaning.ipynb        # step-by-step cleaning with sanity checks
│   ├── 02_eda.ipynb             # charts answering the business questions
│   └── 03_model.ipynb           # delay prediction: Logistic Regression vs Gradient Boosting
├── dashboard/
│   ├── AirlineDashboard.pbip    # ← open this in Power BI Desktop
│   ├── AirlineDashboard.SemanticModel/   # data model + DAX measures (TMDL)
│   ├── AirlineDashboard.Report/          # report pages and visuals (PBIR)
│   ├── build_pbip.py            # regenerates the Power BI project
│   ├── measures.dax             # all DAX measures, commented
│   ├── airline_theme.json       # report colour theme
│   └── POWER_BI_GUIDE.md        # how to build the dashboard by hand, step by step
└── reports/
    ├── figures/                 # charts saved by the notebooks
    └── dashboard/               # dashboard screenshots
```

---

## Getting started

### 1. Set up Python (Windows PowerShell)
```powershell
git clone <your-repo-url>
cd airline-analytics
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
*(macOS/Linux: `source .venv/bin/activate`)*

### 2. Run the pipeline
```powershell
python src/generate_sample_data.py   # creates data/raw/sample_flights.csv
python src/clean.py                  # -> data/processed/flights_clean.csv + .parquet
python src/run_sql.py                # prints all KPI tables
```

### 3. Explore the notebooks
```powershell
python -m ipykernel install --sys-prefix --name airline-analytics --display-name "Python (airline-analytics)"
python -m notebook
```
Open `notebooks/01` → `03`. Or run them all at once:
```powershell
python -m nbconvert --to notebook --execute --inplace notebooks/01_cleaning.ipynb notebooks/02_eda.ipynb notebooks/03_model.ipynb
```

### 4. Open the dashboard
```powershell
python dashboard/build_pbip.py       # points the dashboard at YOUR copy of the data
```
1. Open `dashboard/AirlineDashboard.pbip` in **Power BI Desktop** (free, Windows).
2. Click **Refresh now** in the yellow banner, or **Home → Refresh**. The data loads in about 30 seconds.

> Power BI can only read files from absolute paths. `build_pbip.py` writes the path of your local
> `flights_clean.csv` into the model. You can also change it in Power BI under
> **Transform data → Edit parameters → DataFile**.

---

## Using real data
1. Go to [transtats.bts.gov](https://www.transtats.bts.gov) → *Airline On-Time Performance Data* →
   *Reporting Carrier On-Time Performance (1987–present)*.
2. Select the fields `FL_DATE, OP_UNIQUE_CARRIER, ORIGIN, DEST, CRS_DEP_TIME, DEP_TIME, DEP_DELAY,
   CRS_ARR_TIME, ARR_TIME, ARR_DELAY, CANCELLED, CANCELLATION_CODE, DIVERTED, DISTANCE,
   CARRIER_DELAY, WEATHER_DELAY, NAS_DELAY, SECURITY_DELAY, LATE_AIRCRAFT_DELAY`.
3. Download one CSV per month into `data/raw/` and delete `sample_flights.csv`.
4. Add any extra carriers and airports to `src/lookups.py`, then rerun steps 2–4 above.

## Methodology notes
- **On-time** follows the US DOT definition: arriving no more than 15 minutes after schedule. Cancelled and
  diverted flights are excluded from delay metrics but count towards cancellation and diversion rates.
- Delay-cause columns are blank when a flight wasn't delayed, so blanks are filled with 0.
- The model only uses information known **before departure** (airline, airports, month, weekday,
  hour, distance). Departure delay and the delay causes are left out because they would leak the answer.
  Classes are imbalanced (26% delayed), so the model is judged on ROC-AUC, precision and recall rather than accuracy.

## Ideas to extend
- Join NOAA weather data by airport and date to improve the model
- Use a time-based train/test split (train Jan–Oct, test Nov–Dec)
- Predict delay *minutes* (regression) and tune hyperparameters
- Publish the dashboard to Power BI Service with scheduled refresh

## License
Released under the [MIT License](LICENSE).
