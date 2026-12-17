"""Generate the Power BI Project (AirlineDashboard.pbip) for this repo.

Writes a semantic model (TMDL: tables, Dates table, measures, relationship)
and a report (PBIR: 4 pages of visuals) that Power BI Desktop opens directly.

Usage:
    python dashboard/build_pbip.py
Then open dashboard/AirlineDashboard.pbip in Power BI Desktop and click Refresh.
"""
import json
import shutil
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "AirlineDashboard"
CSV_PATH = ROOT / "data" / "processed" / "flights_clean.csv"
SM = HERE / f"{NAME}.SemanticModel"
RP = HERE / f"{NAME}.Report"

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False))


def q(name: str) -> str:
    """Quote a TMDL object name."""
    return "'" + name.replace("'", "''") + "'"


# ======================================================================
# Semantic model (TMDL)
# ======================================================================
FLIGHT_COLUMNS = [
    # name, TMDL type, M type, extra properties
    ("flight_date", "dateTime", "type date", ["formatString: yyyy-mm-dd"]),
    ("carrier", "string", "type text", []),
    ("origin", "string", "type text", []),
    ("dest", "string", "type text", []),
    ("dep_delay", "double", "type number", []),
    ("arr_delay", "double", "type number", []),
    ("cancelled", "int64", "Int64.Type", []),
    ("diverted", "int64", "Int64.Type", []),
    ("distance", "double", "type number", []),
    ("carrier_delay", "double", "type number", []),
    ("weather_delay", "double", "type number", []),
    ("nas_delay", "double", "type number", []),
    ("security_delay", "double", "type number", []),
    ("late_aircraft_delay", "double", "type number", []),
    ("year", "int64", "Int64.Type", []),
    ("month", "int64", "Int64.Type", []),
    ("month_name", "string", "type text", ["sortByColumn: month"]),
    ("weekday", "int64", "Int64.Type", []),
    ("weekday_name", "string", "type text", ["sortByColumn: weekday"]),
    ("season", "string", "type text", []),
    ("dep_hour", "int64", "Int64.Type", []),
    ("time_of_day", "string", "type text", []),
    ("route", "string", "type text", []),
    ("operated", "int64", "Int64.Type", []),
    ("is_delayed", "double", "type number", []),
    ("total_cause_delay", "double", "type number", []),
    ("cancellation_reason", "string", "type text", []),
    ("distance_group", "string", "type text", []),
    ("carrier_name", "string", "type text", []),
    ("origin_airport_name", "string", "type text", []),
    ("origin_city", "string", "type text", ["dataCategory: City"]),
    ("origin_state", "string", "type text", ["dataCategory: StateOrProvince"]),
    ("origin_lat", "double", "type number", ["dataCategory: Latitude"]),
    ("origin_lon", "double", "type number", ["dataCategory: Longitude"]),
    ("dest_city", "string", "type text", []),
    ("dest_lat", "double", "type number", []),
    ("dest_lon", "double", "type number", []),
]
DROPPED = ["crs_dep_time", "dep_time", "crs_arr_time", "arr_time", "cancellation_code"]

PCT = "0.0%"
MIN = "0.0"
INT = "#,0"
PTS = "+0.0;-0.0;0.0"

# name, DAX, format string ("" = none), display folder
MEASURES = [
    ("Total Flights", "COUNTROWS ( Flights )", INT, "1 Volume"),
    ("Operated Flights", "SUM ( Flights[operated] )", INT, "1 Volume"),
    ("Delayed Flights", "CALCULATE ( COUNTROWS ( Flights ), Flights[is_delayed] = 1 )", INT, "1 Volume"),
    ("On-Time Flights", "[Operated Flights] - [Delayed Flights]", INT, "1 Volume"),
    ("Cancelled Flights", "SUM ( Flights[cancelled] )", INT, "1 Volume"),
    ("Diverted Flights", "SUM ( Flights[diverted] )", INT, "1 Volume"),
    ("OTP %", "DIVIDE ( [On-Time Flights], [Operated Flights] )", PCT, "2 KPIs"),
    ("Delay Rate %", "DIVIDE ( [Delayed Flights], [Operated Flights] )", PCT, "2 KPIs"),
    ("Cancellation Rate %", "DIVIDE ( [Cancelled Flights], [Total Flights] )", "0.00%", "2 KPIs"),
    ("Diversion Rate %", "DIVIDE ( [Diverted Flights], [Total Flights] )", "0.00%", "2 KPIs"),
    ("Avg Arrival Delay (min)", "CALCULATE ( AVERAGE ( Flights[arr_delay] ), Flights[operated] = 1 )", MIN, "2 KPIs"),
    ("Avg Departure Delay (min)", "CALCULATE ( AVERAGE ( Flights[dep_delay] ), Flights[operated] = 1 )", MIN, "2 KPIs"),
    ("Avg Delay When Late (min)", "CALCULATE ( AVERAGE ( Flights[arr_delay] ), Flights[is_delayed] = 1 )", MIN, "2 KPIs"),
    ("Carrier", "SUM ( Flights[carrier_delay] )", INT, "3 Delay causes"),
    ("Weather", "SUM ( Flights[weather_delay] )", INT, "3 Delay causes"),
    ("NAS (air traffic)", "SUM ( Flights[nas_delay] )", INT, "3 Delay causes"),
    ("Security", "SUM ( Flights[security_delay] )", INT, "3 Delay causes"),
    ("Late aircraft", "SUM ( Flights[late_aircraft_delay] )", INT, "3 Delay causes"),
    ("Total Delay (min)", "SUM ( Flights[total_cause_delay] )", INT, "3 Delay causes"),
    ("Late Aircraft Share %", "DIVIDE ( [Late aircraft], [Total Delay (min)] )", PCT, "3 Delay causes"),
    ("OTP % (All Airlines)", "CALCULATE ( [OTP %], REMOVEFILTERS ( Flights[carrier], Flights[carrier_name] ) )", PCT, "4 Comparisons"),
    ("OTP vs Average (pts)", "( [OTP %] - [OTP % (All Airlines)] ) * 100", PTS, "4 Comparisons"),
    ("Airline OTP Rank", "IF ( HASONEVALUE ( Flights[carrier_name] ), RANKX ( ALLSELECTED ( Flights[carrier_name] ), [OTP %], , DESC, DENSE ) )", "0", "4 Comparisons"),
    ("Route Flights (200+)", "VAR n = [Total Flights] RETURN IF ( n >= 200, n )", INT, "4 Comparisons"),
    ("Route OTP %", "IF ( [Total Flights] >= 200, [OTP %] )", PCT, "4 Comparisons"),
    ("Route Avg Delay (min)", "IF ( [Total Flights] >= 200, [Avg Arrival Delay (min)] )", MIN, "4 Comparisons"),
    ("Cancellations", "VAR c = [Cancelled Flights] RETURN IF ( c > 0, c )", INT, "4 Comparisons"),
    ("OTP % Prev Month", "CALCULATE ( [OTP %], DATEADD ( Dates[Date], -1, MONTH ) )", PCT, "5 Time"),
    ("OTP % MoM Change (pts)", "VAR prev = [OTP % Prev Month] RETURN IF ( NOT ISBLANK ( prev ), ( [OTP %] - prev ) * 100 )", PTS, "5 Time"),
    ("Morning Delay Rate %", "CALCULATE ( [Delay Rate %], Flights[dep_hour] >= 6, Flights[dep_hour] <= 9 )", PCT, "5 Time"),
    ("Evening Delay Rate %", "CALCULATE ( [Delay Rate %], Flights[dep_hour] >= 18 )", PCT, "5 Time"),
    ("Evening vs Morning Uplift %", "DIVIDE ( [Evening Delay Rate %], [Morning Delay Rate %] ) - 1", "+0%;-0%;0%", "5 Time"),
    ("Selected Airline Label", "IF ( ISFILTERED ( Flights[carrier_name] ), SELECTEDVALUE ( Flights[carrier_name], \"Multiple airlines\" ), \"All airlines\" )", "", "6 Text"),
    ("Insight - Time of Day", "\"Flights after 6 PM are \" & FORMAT ( [Evening vs Morning Uplift %], \"0%\" ) & \" more likely to be late than 6-9 AM flights\"", "", "6 Text"),
    ("Insight - Late Aircraft", "\"Late-arriving aircraft cause \" & FORMAT ( [Late Aircraft Share %], \"0%\" ) & \" of all delay minutes\"", "", "6 Text"),
    ("Insight - Worst Airport", "VAR t = TOPN ( 1, VALUES ( Flights[origin] ), [OTP %], ASC ) RETURN \"Least reliable airport: \" & CONCATENATEX ( t, Flights[origin], \", \" ) & \" (\" & FORMAT ( CALCULATE ( [OTP %], t ), \"0.0%\" ) & \" on time)\"", "", "6 Text"),
]

DATES_COLUMNS = [
    ("Date", "dateTime", ["isKey", "formatString: yyyy-mm-dd"]),
    ("Year", "int64", ["formatString: 0"]),
    ("Month No", "int64", ["formatString: 0"]),
    ("Month", "string", ["sortByColumn: 'Month No'"]),
    ("Year-Month", "string", []),
    ("Quarter", "string", []),
    ("Weekday No", "int64", ["formatString: 0"]),
    ("Weekday", "string", ["sortByColumn: 'Weekday No'"]),
    ("Is Weekend", "string", []),
]
DATES_DAX = """ADDCOLUMNS (
    CALENDAR ( MIN ( Flights[flight_date] ), MAX ( Flights[flight_date] ) ),
    "Year", YEAR ( [Date] ),
    "Month No", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "Weekday No", WEEKDAY ( [Date], 2 ),
    "Weekday", FORMAT ( [Date], "ddd" ),
    "Is Weekend", IF ( WEEKDAY ( [Date], 2 ) >= 6, "Weekend", "Weekday" )
)"""


def indent(text: str, tabs: int) -> str:
    return "\n".join("\t" * tabs + line for line in text.splitlines())


def build_semantic_model():
    d = SM / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    write(d / "model.tmdl", "\n".join([
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        'annotation PBI_QueryOrder = ["DataFile","Flights"]',
        "",
        "ref table Flights",
        "ref table Dates",
        "ref table _Measures",
        "",
    ]))
    m_path = str(CSV_PATH).replace('"', '""')
    write(d / "expressions.tmdl", "\n".join([
        f'expression DataFile = "{m_path}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        "",
        "\tannotation PBI_ResultType = Text",
        "",
    ]))

    # --- Flights
    lines = ["table Flights", ""]
    for name, typ, _, extra in FLIGHT_COLUMNS:
        lines += [f"\tcolumn {name}", f"\t\tdataType: {typ}"]
        lines += [f"\t\t{e}" for e in extra]
        lines += ["\t\tsummarizeBy: none", f"\t\tsourceColumn: {name}", ""]
    types = ", ".join(f'{{"{n}", {mt}}}' for n, _, mt, _ in FLIGHT_COLUMNS)
    dropped = ", ".join(f'"{c}"' for c in DROPPED)
    m = "\n".join([
        "let",
        '    Source = Csv.Document(File.Contents(DataFile), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        f"    Removed = Table.RemoveColumns(Promoted, {{{dropped}}}),",
        f'    Typed = Table.TransformColumnTypes(Removed, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ])
    lines += ["\tpartition Flights = m", "\t\tmode: import", "\t\tsource =", indent(m, 4), ""]
    write(d / "tables" / "Flights.tmdl", "\n".join(lines))

    # --- Dates (calculated, marked as date table)
    lines = ["table Dates", "\tdataCategory: Time", ""]
    for name, typ, extra in DATES_COLUMNS:
        lines += [f"\tcolumn {q(name)}", f"\t\tdataType: {typ}", "\t\tisNameInferred"]
        lines += [f"\t\t{e}" for e in extra]
        lines += ["\t\tsummarizeBy: none", f"\t\tsourceColumn: [{name}]", ""]
    lines += ["\tpartition Dates = calculated", "\t\tmode: import", "\t\tsource =", indent(DATES_DAX, 4), ""]
    write(d / "tables" / "Dates.tmdl", "\n".join(lines))

    # --- _Measures (measure-only table)
    lines = ["table _Measures", ""]
    for name, dax, fmt, folder in MEASURES:
        lines.append(f"\tmeasure {q(name)} = {dax}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tdisplayFolder: {folder}", ""]
    lines += [
        "\tcolumn Placeholder", "\t\tdataType: int64", "\t\tisHidden", "\t\tisNameInferred",
        "\t\tsummarizeBy: none", "\t\tsourceColumn: [Placeholder]", "",
        "\tpartition _Measures = calculated", "\t\tmode: import",
        '\t\tsource = ROW ( "Placeholder", 0 )', "",
    ]
    write(d / "tables" / "_Measures.tmdl", "\n".join(lines))

    write(d / "relationships.tmdl", "\n".join([
        "relationship Flights_Dates",
        "\tfromColumn: Flights.flight_date",
        "\ttoColumn: Dates.Date",
        "",
    ]))

    write_json(SM / "definition.pbism", {
        "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "settings": {},
    })
    write_json(SM / ".platform", platform("SemanticModel"))


def platform(kind: str):
    return {
        "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": kind, "displayName": NAME},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, NAME + kind))},
    }


# ======================================================================
# Report (PBIR)
# ======================================================================
def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def measure(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def column(table, name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


# Friendly headers for raw column names when they appear in tables and axes
DISPLAY_NAMES = {
    "carrier_name": "Airline", "origin": "Airport", "route": "Route",
    "weekday_name": "Weekday", "dep_hour": "Departure hour", "season": "Season",
    "cancellation_reason": "Reason",
}


def proj(field):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if prop in DISPLAY_NAMES:
        p["displayName"] = DISPLAY_NAMES[prop]
    return p


def query_ref(field):
    return proj(field)["queryRef"]


def props(**kw):
    return [{"properties": {k: (lit(v) if not isinstance(v, dict) else v) for k, v in kw.items()}}]


def container(title=None, subtitle=None):
    o = {}
    if title:
        o["title"] = props(show=True, text=title, fontSize=12.0)
    else:
        o["title"] = props(show=False)
    if subtitle:
        o["subTitle"] = props(show=True, text=subtitle)
    return o


def visual(name, vtype, pos, roles=None, title=None, subtitle=None, objects=None, sort=None,
           sync=None, z=0):
    x, y, w, h = pos
    v = {"visualType": vtype, "drillFilterOtherVisuals": True}
    if roles:
        v["query"] = {"queryState": {r: {"projections": [proj(f) for f in fs]} for r, fs in roles.items()}}
        if sort:
            field, direction = sort
            v["query"]["sortDefinition"] = {"sort": [{"field": field, "direction": direction}],
                                            "isDefaultSort": False}
    if objects:
        v["objects"] = objects
    v["visualContainerObjects"] = container(title, subtitle)
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return name, {
        "$schema": f"{SCHEMA}/item/report/definition/visualContainer/1.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": v,
    }


def textbox(name, pos, paragraphs, z=0):
    x, y, w, h = pos
    paras = []
    for text, size, bold, colr in paragraphs:
        style = {"fontSize": f"{size}pt", "color": colr}
        if bold:
            style["fontWeight"] = "bold"
        paras.append({"textRuns": [{"value": text, "textStyle": style}]})
    return name, {
        "$schema": f"{SCHEMA}/item/report/definition/visualContainer/1.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paras}}]},
            "visualContainerObjects": {"background": props(show=False), "border": props(show=False)},
            "drillFilterOtherVisuals": True,
        },
    }


def card(name, pos, m, label=None, font=24.0, wrap=False, z=0):
    objects = {
        "labels": props(fontSize=font, color=color("#191919")),
        "categoryLabels": props(show=True, fontSize=10.0, color=color("#666666")),
    }
    if wrap:
        objects["wordWrap"] = props(show=True)
        objects["categoryLabels"] = props(show=False)
    title = label if wrap else None
    return visual(name, "card", pos, {"Values": [measure(m)]}, title=title, objects=objects, z=z)


def gradient(field, low, high):
    """Sequential one-hue fill rule driven by a measure."""
    return {"solid": {"color": {"expr": {"FillRule": {
        "Input": field,
        "FillRule": {"linearGradient2": {
            "min": {"color": {"Literal": {"Value": f"'{low}'"}}},
            "max": {"color": {"Literal": {"Value": f"'{high}'"}}},
            "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}},
        }},
    }}}}}


BLUE = "#257de0"
LIGHT_BLUE = "#e5f0fc"
MID_BLUE = "#338ced"
INK2 = "#666666"


def header(prefix, title, subtitle):
    """Title + the 4 synced slicers that sit at the top of every page."""
    vs = [textbox(f"{prefix}_title", (20, 10, 410, 60), [
        (title, 18, True, "#191919"),
        (subtitle, 9, False, INK2),
    ])]
    slicers = [
        ("Date", column("Dates", "Date"), "Between"),
        ("Airline", column("Flights", "carrier_name"), "Dropdown"),
        ("Origin airport", column("Flights", "origin"), "Dropdown"),
        ("Season", column("Flights", "season"), "Dropdown"),
    ]
    for i, (label, field, mode) in enumerate(slicers):
        vs.append(visual(
            f"{prefix}_slicer_{i}", "slicer", (440 + i * 207, 10, 197, 60),
            {"Values": [field]},
            objects={"data": props(mode=mode), "header": props(show=True, text=label, fontSize=9.0)},
            sync=f"sync_{field['Column']['Property']}", z=i + 1,
        ))
    return vs


def page_overview():
    p = "ov"
    vs = header(p, "Airline Performance Overview", "US domestic flights · sample data (synthetic, for practice)")
    kpis = [("Total Flights", "Total flights"), ("OTP %", "On-time performance"),
            ("Avg Arrival Delay (min)", "Avg arrival delay (min)"),
            ("Cancellation Rate %", "Cancellation rate"), ("Diversion Rate %", "Diversion rate")]
    for i, (m, _) in enumerate(kpis):
        vs.append(card(f"{p}_kpi_{i}", (20 + i * 250, 82, 238, 96), m, z=10 + i))
    vs.append(visual(f"{p}_otp_trend", "lineChart", (20, 190, 615, 250),
                     {"Category": [column("Dates", "Year-Month")], "Y": [measure("OTP %")]},
                     title="On-time performance by month", z=20,
                     sort=(column("Dates", "Year-Month"), "Ascending")))
    vs.append(visual(f"{p}_cancel_trend", "clusteredColumnChart", (645, 190, 615, 250),
                     {"Category": [column("Dates", "Year-Month")], "Y": [measure("Cancellation Rate %")]},
                     title="Cancellation rate by month", z=21,
                     sort=(column("Dates", "Year-Month"), "Ascending")))
    vs.append(visual(f"{p}_otp_airline", "clusteredBarChart", (20, 452, 615, 258),
                     {"Category": [column("Flights", "carrier_name")], "Y": [measure("OTP %")]},
                     title="On-time performance by airline", z=22,
                     sort=(measure("OTP %"), "Descending"),
                     objects={"labels": props(show=True, color=color(INK2))}))
    insights = [("Insight - Late Aircraft", "Biggest delay driver"),
                ("Insight - Time of Day", "When delays happen"),
                ("Insight - Worst Airport", "Where to look first")]
    for i, (m, label) in enumerate(insights):
        vs.append(card(f"{p}_insight_{i}", (645, 452 + i * 88, 615, 82), m, label=label,
                       font=12.0, wrap=True, z=30 + i))
    return "overview", "Executive Overview", vs


def page_airlines():
    p = "al"
    vs = header(p, "Airline Comparison", "Which airlines perform best, and why")
    table_fields = [column("Flights", "carrier_name"), measure("Total Flights"), measure("OTP %"),
                    measure("OTP vs Average (pts)"), measure("Avg Arrival Delay (min)"),
                    measure("Cancellation Rate %")]
    vs.append(visual(f"{p}_scorecard", "tableEx", (20, 82, 760, 320), {"Values": table_fields},
                     title="Airline scorecard", z=10, sort=(measure("OTP %"), "Descending"),
                     objects={
                         "columnFormatting": [{
                             "properties": {"dataBars": {
                                 "positiveColor": color("#84b9f3"),
                                 "negativeColor": color("#ec4647"),
                                 "axisColor": color("#c2c2c2"),
                                 "reverseDirection": lit(False),
                                 "hideText": lit(False),
                             }},
                             "selector": {"metadata": query_ref(measure("OTP %"))},
                         }],
                         "values": props(fontSize=10.0),
                         "columnHeaders": props(fontSize=10.0),
                     }))
    causes = ["Late aircraft", "Carrier", "NAS (air traffic)", "Weather", "Security"]
    vs.append(visual(f"{p}_cause_mix", "hundredPercentStackedBarChart", (790, 82, 470, 628),
                     {"Category": [column("Flights", "carrier_name")], "Y": [measure(c) for c in causes]},
                     title="Delay cause mix by airline", subtitle="Share of delay minutes", z=11,
                     sort=(column("Flights", "carrier_name"), "Ascending"),
                     objects={"legend": props(show=True, position="Top")}))
    vs.append(visual(f"{p}_scatter", "scatterChart", (20, 412, 760, 298),
                     {"Category": [column("Flights", "carrier_name")],
                      "X": [measure("Avg Arrival Delay (min)")],
                      "Y": [measure("Cancellation Rate %")],
                      "Size": [measure("Total Flights")]},
                     title="Delay vs cancellations", subtitle="Bubble size = number of flights", z=12,
                     objects={"categoryLabels": props(show=True, color=color(INK2)),
                              "dataPoint": [{"properties": {"fill": color(BLUE)}}]}))
    return "airlines", "Airline Comparison", vs


def page_airports():
    p = "ap"
    vs = header(p, "Airports & Routes", "Where the delays and cancellations happen")
    # Scatter instead of a map: Power BI ships with map visuals switched off,
    # so a map would be blank for anyone who clones the repo.
    vs.append(visual(f"{p}_traffic_vs_delay", "scatterChart", (20, 82, 760, 380),
                     {"Category": [column("Flights", "origin")],
                      "X": [measure("Total Flights")],
                      "Y": [measure("Delay Rate %")]},
                     title="Airport traffic vs delay rate",
                     subtitle="Each dot is an origin airport · top right = busy and often late", z=10,
                     objects={"categoryLabels": props(show=True, color=color(INK2)),
                              "dataPoint": [{"properties": {"fill": color(BLUE)}}]}))
    vs.append(visual(f"{p}_worst_airports", "clusteredBarChart", (790, 82, 470, 380),
                     {"Category": [column("Flights", "origin")], "Y": [measure("OTP %")]},
                     title="On-time performance by airport", subtitle="Least reliable at the top", z=11,
                     sort=(measure("OTP %"), "Ascending"),
                     objects={"labels": props(show=True, color=color(INK2))}))
    vs.append(visual(f"{p}_routes", "tableEx", (20, 472, 760, 238),
                     {"Values": [column("Flights", "route"), measure("Route Flights (200+)"),
                                 measure("Route OTP %"), measure("Route Avg Delay (min)")]},
                     title="Least reliable routes", subtitle="Routes with 200+ flights", z=12,
                     sort=(measure("Route OTP %"), "Ascending"),
                     objects={"total": props(totals=False)}))
    vs.append(visual(f"{p}_cancel_reasons", "clusteredBarChart", (790, 472, 470, 238),
                     {"Category": [column("Flights", "cancellation_reason")], "Y": [measure("Cancellations")]},
                     title="Why flights are cancelled", z=13,
                     sort=(measure("Cancellations"), "Descending"),
                     objects={"labels": props(show=True, color=color(INK2))}))
    return "airports", "Airports & Routes", vs


def page_time():
    p = "tm"
    vs = header(p, "Time Patterns", "When delays happen: hour, weekday, month, season")
    rate = measure("Delay Rate %")
    vs.append(visual(f"{p}_heatmap", "pivotTable", (20, 82, 1240, 230),
                     {"Rows": [column("Flights", "weekday_name")],
                      "Columns": [column("Flights", "dep_hour")],
                      "Values": [rate]},
                     title="Share of flights delayed by weekday and departure hour", z=10,
                     objects={
                         "values": [{
                             "properties": {"backColor": gradient(rate, LIGHT_BLUE, MID_BLUE)},
                             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                          "metadata": query_ref(rate)},
                         }],
                         "subTotals": props(rowSubtotals=False, columnSubtotals=False),
                     }))
    vs.append(visual(f"{p}_by_hour", "clusteredColumnChart", (20, 322, 615, 388),
                     {"Category": [column("Flights", "dep_hour")], "Y": [rate]},
                     title="Delay rate by scheduled departure hour", z=11,
                     sort=(column("Flights", "dep_hour"), "Ascending"),
                     objects={"categoryAxis": props(axisType="Categorical")}))
    vs.append(visual(f"{p}_by_month", "lineChart", (645, 322, 395, 388),
                     {"Category": [column("Dates", "Month")], "Y": [measure("OTP %")]},
                     title="On-time performance by month", z=12,
                     sort=(column("Dates", "Month"), "Ascending")))
    vs.append(card(f"{p}_uplift", (1050, 322, 210, 150), "Evening vs Morning Uplift %", z=13))
    vs.append(visual(f"{p}_season", "clusteredBarChart", (1050, 482, 210, 228),
                     {"Category": [column("Flights", "season")], "Y": [rate]},
                     title="Delay rate by season", z=14,
                     sort=(rate, "Descending")))
    return "time", "Time Patterns", vs


def build_report():
    d = RP / "definition"
    write_json(d / "version.json", {
        "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    })
    write_json(d / "report.json", {
        "$schema": f"{SCHEMA}/item/report/definition/report/1.0.0/schema.json",
        "themeCollection": {
            "customTheme": {"name": "airline_theme.json", "reportVersionAtImport": "5.59",
                            "type": "RegisteredResources"},
        },
        "layoutOptimization": "None",
        "resourcePackages": [{
            "name": "RegisteredResources", "type": "RegisteredResources",
            "items": [{"name": "airline_theme.json", "path": "airline_theme.json", "type": "CustomTheme"}],
        }],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True},
    })
    theme_dst = RP / "StaticResources" / "RegisteredResources" / "airline_theme.json"
    theme_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / "airline_theme.json", theme_dst)

    pages = [page_overview(), page_airlines(), page_airports(), page_time()]
    write_json(d / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p[0] for p in pages],
        "activePageName": pages[0][0],
    })
    for name, display, visuals in pages:
        pd_ = d / "pages" / name
        write_json(pd_ / "page.json", {
            "$schema": f"{SCHEMA}/item/report/definition/page/1.0.0/schema.json",
            "name": name, "displayName": display, "displayOption": "FitToPage",
            "height": 720, "width": 1280,
        })
        for vname, vjson in visuals:
            write_json(pd_ / "visuals" / vname / "visual.json", vjson)

    write_json(RP / "definition.pbir", {
        "$schema": f"{SCHEMA}/item/report/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}},
    })
    write_json(RP / ".platform", platform("Report"))


def main():
    for folder in (SM, RP):
        if folder.exists():
            shutil.rmtree(folder)
    build_semantic_model()
    build_report()
    write_json(HERE / f"{NAME}.pbip", {
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    print(f"Built {HERE / (NAME + '.pbip')}")


if __name__ == "__main__":
    main()
