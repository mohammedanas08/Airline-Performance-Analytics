-- Airline Performance Analytics: KPI queries
-- Table: flights (built from data/processed/flights_clean.parquet by src/run_sql.py)
-- Works in DuckDB and PostgreSQL. Each query starts with "-- name:" so run_sql.py can run them one by one.
-- OTP (on-time performance) = share of operated flights arriving <= 15 min late.

-- name: overall_kpis
SELECT
    COUNT(*)                                                    AS scheduled_flights,
    SUM(operated)                                               AS operated_flights,
    ROUND(100.0 * (1 - AVG(is_delayed)), 2)                     AS otp_pct,
    ROUND(AVG(CASE WHEN operated = 1 THEN arr_delay END), 1)    AS avg_arr_delay_min,
    ROUND(AVG(CASE WHEN operated = 1 THEN dep_delay END), 1)    AS avg_dep_delay_min,
    ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct,
    ROUND(100.0 * AVG(diverted), 2)                             AS divert_rate_pct
FROM flights;

-- name: airline_ranking
SELECT
    carrier,
    carrier_name,
    COUNT(*)                                                    AS flights,
    ROUND(100.0 * (1 - AVG(is_delayed)), 2)                     AS otp_pct,
    ROUND(AVG(CASE WHEN operated = 1 THEN arr_delay END), 1)    AS avg_arr_delay_min,
    ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct,
    RANK() OVER (ORDER BY 1 - AVG(is_delayed) DESC)             AS otp_rank
FROM flights
GROUP BY carrier, carrier_name
ORDER BY otp_rank;

-- name: worst_origin_airports
SELECT
    origin,
    origin_city,
    COUNT(*)                                                    AS departures,
    ROUND(100.0 * (1 - AVG(is_delayed)), 2)                     AS otp_pct,
    ROUND(AVG(CASE WHEN operated = 1 THEN dep_delay END), 1)    AS avg_dep_delay_min,
    ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct
FROM flights
GROUP BY origin, origin_city
HAVING COUNT(*) >= 1000
ORDER BY otp_pct ASC
LIMIT 10;

-- name: worst_routes
SELECT
    route,
    COUNT(*)                                                    AS flights,
    ROUND(100.0 * (1 - AVG(is_delayed)), 2)                     AS otp_pct,
    ROUND(AVG(CASE WHEN operated = 1 THEN arr_delay END), 1)    AS avg_arr_delay_min
FROM flights
GROUP BY route
HAVING COUNT(*) >= 200
ORDER BY otp_pct ASC
LIMIT 10;

-- name: delay_minutes_by_cause
WITH totals AS (
    SELECT 'Carrier'        AS cause, SUM(carrier_delay)       AS minutes FROM flights
    UNION ALL SELECT 'Weather',        SUM(weather_delay)       FROM flights
    UNION ALL SELECT 'NAS (air traffic)', SUM(nas_delay)        FROM flights
    UNION ALL SELECT 'Security',       SUM(security_delay)      FROM flights
    UNION ALL SELECT 'Late aircraft',  SUM(late_aircraft_delay) FROM flights
)
SELECT
    cause,
    minutes,
    ROUND(100.0 * minutes / SUM(minutes) OVER (), 2)            AS share_pct
FROM totals
ORDER BY minutes DESC;

-- name: monthly_trend
SELECT
    month,
    month_name,
    COUNT(*)                                                    AS flights,
    ROUND(100.0 * (1 - AVG(is_delayed)), 2)                     AS otp_pct,
    ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct,
    ROUND(100.0 * (1 - AVG(is_delayed))
          - LAG(100.0 * (1 - AVG(is_delayed))) OVER (ORDER BY month), 2) AS otp_change_vs_prev_month
FROM flights
GROUP BY month, month_name
ORDER BY month;

-- name: delay_by_hour
SELECT
    dep_hour,
    COUNT(*)                                                    AS flights,
    ROUND(100.0 * AVG(is_delayed), 2)                           AS delayed_pct,
    ROUND(AVG(CASE WHEN operated = 1 THEN arr_delay END), 1)    AS avg_arr_delay_min
FROM flights
GROUP BY dep_hour
ORDER BY dep_hour;

-- name: delay_by_weekday
SELECT
    weekday,
    weekday_name,
    ROUND(100.0 * AVG(is_delayed), 2)                           AS delayed_pct
FROM flights
GROUP BY weekday, weekday_name
ORDER BY weekday;

-- name: cancellation_reasons
SELECT
    cancellation_reason,
    COUNT(*)                                                    AS cancellations,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)          AS share_pct
FROM flights
WHERE cancelled = 1
GROUP BY cancellation_reason
ORDER BY cancellations DESC;

-- name: best_airline_per_airport
-- For each origin airport, the carrier with the best OTP (minimum 300 departures)
WITH stats AS (
    SELECT
        origin,
        carrier_name,
        COUNT(*)                                                AS departures,
        1 - AVG(is_delayed)                                     AS otp,
        ROW_NUMBER() OVER (PARTITION BY origin ORDER BY 1 - AVG(is_delayed) DESC) AS rn
    FROM flights
    GROUP BY origin, carrier_name
    HAVING COUNT(*) >= 300
)
SELECT origin, carrier_name, departures, ROUND(100.0 * otp, 2) AS otp_pct
FROM stats
WHERE rn = 1
ORDER BY origin;
