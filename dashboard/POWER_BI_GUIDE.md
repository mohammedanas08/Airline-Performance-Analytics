# Power BI Dashboard: Build Guide

> **The finished dashboard is already in this folder:** open `AirlineDashboard.pbip` (see the
> main README). This guide shows how to build the same dashboard by hand, which is useful for
> learning Power BI or explaining your work in an interview.

Files in this folder:
- `measures.dax`: every DAX formula you need (copy and paste them one at a time)
- `airline_theme.json`: colours and fonts for the report
- Save your report here as `airline_dashboard.pbix`

Time needed: about 2–3 hours the first time.

---

## Part 1: Load and prepare the data

### 1.1 Import
1. Open **Power BI Desktop** → **Get data** → **Text/CSV**.
2. Pick `data\processed\flights_clean.csv` → **Transform Data** (not Load).

### 1.2 Clean up in Power Query
1. Rename the query (right panel) from `flights_clean` to **Flights**.
2. Check the column types (click the icon left of each column name):

| Column(s) | Type |
|---|---|
| `flight_date` | Date |
| `arr_delay`, `dep_delay`, `distance`, the 5 `*_delay` cause columns, `total_cause_delay` | Decimal number |
| `is_delayed` | Decimal number (it has blanks for cancelled flights, which is correct) |
| `cancelled`, `diverted`, `operated`, `month`, `weekday`, `dep_hour`, `year` | Whole number |
| `origin_lat`, `origin_lon`, `dest_lat`, `dest_lon` | Decimal number |
| everything else | Text |

3. Remove the columns you won't use, so the report runs faster: `crs_dep_time`, `dep_time`, `crs_arr_time`, `arr_time`, `cancellation_code`.
4. **Close & Apply**.

### 1.3 Model setup
1. **Date table:** Modeling → **New table** → paste the `Dates = ...` block from `measures.dax`.
2. Select the Dates table → **Table tools → Mark as date table** → column `Date`.
3. **Model view** (left sidebar, 3rd icon): drag `Dates[Date]` onto `Flights[flight_date]`. Check that it's *Many to one* with single filter direction.
4. **Sort order** (Data view → select a column → *Sort by column*):
   - `Dates[Month]` by `Dates[Month No]`
   - `Dates[Weekday]` by `Dates[Weekday No]`
   - `Flights[weekday_name]` by `Flights[weekday]`
   - `Flights[month_name]` by `Flights[month]`
5. **Map columns:** select `origin_lat` → Column tools → Data category = **Latitude**; `origin_lon` → **Longitude**. Set `origin_city` to **City**.
6. **Measures table:** Home → **Enter data** → name it `_Measures` → Load. Then add every measure from `measures.dax` (Home → **New measure**, paste one block, Enter). Afterwards, delete the blank `Column1`.
7. **Format measures:** select each `%` measure → Measure tools → Format **Percentage**, 1 decimal. Format the `(min)` measures as Decimal with 1 decimal place.

### 1.4 Apply the theme
**View → Themes → Browse for themes** → select `airline_theme.json`.

---

## Part 2: Build the pages

Canvas: View → Page view → **Fit to page**; keep the default 16:9 (1280 × 720).
Put a **slicer panel** at the top of every page in the same spot, and sync the slicers
(View → **Sync slicers**) so a filter set on one page applies to all pages.

**Slicers (top row on every page):** `Dates[Date]` (Between style) · `Flights[carrier_name]` (Dropdown) · `Flights[origin]` (Dropdown) · `Flights[season]` (Tile)

---

### Page 1: Executive Overview
*Question: how are we doing overall?*

| Visual | Fields | Notes |
|---|---|---|
| Text box (title) | "Airline Performance Overview" | Add a small Card with `Data Note` under it while using sample data |
| **5 Cards** in a row | `Total Flights` · `OTP %` · `Avg Arrival Delay (min)` · `Cancellation Rate %` · `Diversion Rate %` | New Card visual: add `OTP % MoM Change (pts)` as a reference label on the OTP card |
| **Line chart**: OTP trend | X: `Dates[Year-Month]` · Y: `OTP %` | Turn on data labels for the last point only, or turn markers on |
| **Column chart**: cancellations trend | X: `Dates[Year-Month]` · Y: `Cancellation Rate %` | Put it **next to or under** the line chart, never on a second Y axis of the same chart |
| **Bar chart**: OTP by airline | Y: `carrier_name` · X: `OTP %` | Sort by OTP descending; add a constant line (Analytics pane) at the average |
| 2 Cards (insights) | `Insight - Time of Day` · `Insight - Late Aircraft` | Small text, these give the "so what" |

---

### Page 2: Airline Comparison
*Question: which airlines perform best and why?*

| Visual | Fields | Notes |
|---|---|---|
| **Table** (scorecard) | `carrier_name`, `Total Flights`, `OTP %`, `Avg Arrival Delay (min)`, `Cancellation Rate %`, `OTP vs Average (pts)`, `Airline OTP Rank` | Conditional formatting → **Data bars** on `OTP %`; **Icons** on `OTP vs Average (pts)` (▲ above 0, ▼ below 0) |
| **100% stacked bar**: delay cause mix | Y: `carrier_name` · X: the 5 cause measures (`Carrier`, `Weather`, `NAS`, `Security`, `Late Aircraft Delay (min)`) | Legend on top. Shows *why* each airline is late |
| **Scatter chart** | X: `Avg Arrival Delay (min)` · Y: `Cancellation Rate %` · Values: `carrier_name` · Size: `Total Flights` | Keep one colour. Turn on category labels so each dot is named |
| Card | `Selected Airline Label` | Use as the page subtitle |

---

### Page 3: Airports & Routes
*Question: where are the problems?*

| Visual | Fields | Notes |
|---|---|---|
| **Scatter**: airport traffic vs delays | Values: `origin` · X: `Total Flights` · Y: `Delay Rate %` | Turn on category labels. Dots in the top right are busy *and* often late. (The finished dashboard uses this instead of a map because Power BI ships with map visuals switched off. To use a **Map** instead, enable it under File → Options → Security → *Use Map and Filled Map visuals*, then put `origin_lat`/`origin_lon` in Latitude/Longitude.) |
| **Bar chart**: worst airports | Y: `origin` · X: `OTP %` | Filters pane → `origin` → **Top N** = 10, *Bottom*, by `OTP %` |
| **Table**: worst routes | `route`, `Total Flights`, `OTP %`, `Avg Arrival Delay (min)` | Visual filter: `Total Flights` ≥ 200; sort by OTP ascending; show the top 10 |
| **Donut / bar**: cancellation reasons | Legend: `cancellation_reason` · Values: `Cancelled Flights` | Bar is easier to read than a donut; at most 4 categories |

---

### Page 4: Time Patterns
*Question: when do delays happen?*

| Visual | Fields | Notes |
|---|---|---|
| **Matrix heatmap** | Rows: `weekday_name` · Columns: `dep_hour` · Values: `Delay Rate %` | Conditional formatting → **Background colour** → gradient, one hue (white → dark blue). Make cells small; turn off totals |
| **Column chart**: delays by hour | X: `dep_hour` · Y: `Delay Rate %` | Shows delays building up through the day |
| **Line chart**: monthly OTP | X: `Dates[Month]` · Y: `OTP %` | Summer and December dips |
| **Column chart**: by season | X: `season` · Y: `Delay Rate %` | |
| Card | `Evening vs Morning Uplift %` | Label: "Evening vs morning delay risk" |

---

## Part 3: Polish (this is what makes it look professional)

1. **Alignment:** select visuals → Format → **Align** / **Distribute**. Keep equal gaps (about 12 px).
2. **Titles that state findings:** "Late aircraft cause 43% of delay minutes" works better than "Delay causes".
3. **Tooltips:** add `Total Flights` and `Avg Arrival Delay (min)` to every chart's Tooltips well.
4. **Navigation:** Insert → Buttons → **Navigator → Page navigator** at the top. Hide the page tabs when you publish.
5. **Drill-through:** create a hidden page "Airport Detail" with `origin` in the *Drill through* well. Right-clicking an airport anywhere then opens its detail page.
6. **Consistent colour:** one airline should keep the same colour on every page. Don't colour bars by rank. Leave single-measure bar charts in one colour.
7. **Check it:** click through every slicer combination and make sure no visual shows errors or blanks.

---

## Part 4: Share it
- **Power BI Service** (free with a work/school account): Home → **Publish** → My workspace.
- **No account?** File → **Export → PDF**, and take screenshots of each page for your GitHub README (save them in `reports/figures/`).
- Mention the dashboard in the README's *Dashboard* section, with one screenshot per page.

---

## Checking your numbers
Your cards should match the SQL output from `python src/run_sql.py`:

| KPI | Expected (sample data) |
|---|---|
| Total Flights | 200,000 |
| OTP % | 73.8% |
| Cancellation Rate % | 1.6% |
| Best airline OTP | Hawaiian Airlines, 82.6% |
| Worst airport | EWR |

If OTP doesn't match, check that `is_delayed` is a number (not text) and that blanks weren't replaced with 0.
