-- Advanced SQL queries demonstrating CTEs, window functions, and analytical patterns


-- 1. Year-over-year listening growth
--    Uses LAG() to compare each year to the previous one
WITH yearly AS (
    SELECT
        strftime('%Y', ts) AS year,
        COUNT(*)                              AS plays,
        ROUND(SUM(ms_played) / 3600000.0, 1) AS hours
    FROM plays
    GROUP BY year
)
SELECT
    year,
    plays,
    hours,
    LAG(plays) OVER (ORDER BY year)  AS prev_year_plays,
    ROUND(
        (plays - LAG(plays) OVER (ORDER BY year)) * 100.0
        / LAG(plays) OVER (ORDER BY year),
    1) AS yoy_growth_pct
FROM yearly
ORDER BY year;


-- 2. Running cumulative hours listened over time
--    Uses SUM() OVER with a window frame to build a running total
SELECT
    strftime('%Y-%m', ts)                                             AS month,
    COUNT(*)                                                          AS plays,
    ROUND(SUM(ms_played) / 3600000.0, 1)                             AS hours_this_month,
    ROUND(SUM(SUM(ms_played)) OVER (ORDER BY strftime('%Y-%m', ts))
          / 3600000.0, 1)                                            AS cumulative_hours
FROM plays
GROUP BY month
ORDER BY month;


-- 3. Listening streaks - longest consecutive days with at least one play
--    Subtracts a row_number from each date to group consecutive days into the same "island"
WITH daily AS (
    SELECT DISTINCT date(ts) AS day
    FROM plays
),
islands AS (
    SELECT
        day,
        date(day, '-' || (ROW_NUMBER() OVER (ORDER BY day)) || ' days') AS grp
    FROM daily
)
SELECT
    MIN(day)     AS streak_start,
    MAX(day)     AS streak_end,
    COUNT(*)     AS streak_days
FROM islands
GROUP BY grp
ORDER BY streak_days DESC
LIMIT 10;


-- 4. Artist percentile ranking by play count
--    NTILE(100) assigns each artist a percentile bucket; useful for understanding the long tail
SELECT
    artist_name,
    plays,
    NTILE(100) OVER (ORDER BY plays)                    AS percentile,
    ROUND(plays * 100.0 / SUM(plays) OVER (), 2)        AS pct_of_total_plays
FROM (
    SELECT artist_name, COUNT(*) AS plays
    FROM plays
    GROUP BY artist_name
)
ORDER BY plays DESC
LIMIT 20;


-- 5. Top 3 artists per year
--    RANK() OVER PARTITION shows how your favourite artists changed year to year
WITH yearly_artist AS (
    SELECT
        strftime('%Y', ts)  AS year,
        artist_name,
        COUNT(*)            AS plays,
        RANK() OVER (
            PARTITION BY strftime('%Y', ts)
            ORDER BY COUNT(*) DESC
        )                   AS rnk
    FROM plays
    GROUP BY year, artist_name
)
SELECT year, rnk, artist_name, plays
FROM yearly_artist
WHERE rnk <= 3
ORDER BY year, rnk;


-- 7. New artist discovery rate per month
--    First occurrence of each artist; counts how many artists you heard for the first time each month
WITH first_plays AS (
    SELECT
        artist_name,
        MIN(ts) AS first_ts
    FROM plays
    WHERE track_name IS NOT NULL
    GROUP BY artist_name
)
SELECT
    strftime('%Y-%m', first_ts) AS month,
    COUNT(*)                    AS new_artists_discovered
FROM first_plays
GROUP BY month
ORDER BY month;


-- 8. Most-played track per month
--    RANK() OVER PARTITION finds the #1 track for each calendar month
WITH monthly_track AS (
    SELECT
        strftime('%Y-%m', ts)   AS month,
        track_name,
        artist_name,
        COUNT(*)                AS plays,
        RANK() OVER (
            PARTITION BY strftime('%Y-%m', ts)
            ORDER BY COUNT(*) DESC
        )                       AS rnk
    FROM plays
    WHERE track_name IS NOT NULL
    GROUP BY month, track_name, artist_name
)
SELECT month, track_name, artist_name, plays
FROM monthly_track
WHERE rnk = 1
ORDER BY month;


-- 9. Repeat listening - tracks played 3+ times in a single day
--    Surfaces obsessive replays; the date() strips the time component for grouping
SELECT
    date(ts)        AS day,
    track_name,
    artist_name,
    COUNT(*)        AS plays_that_day
FROM plays
WHERE track_name IS NOT NULL
GROUP BY day, track_name, artist_name
HAVING plays_that_day >= 3
ORDER BY plays_that_day DESC, day DESC
LIMIT 20;


-- 6. Skip rate correlation with shuffle mode and time of day
--    Groups plays into time-of-day buckets then compares skip and shuffle rates
SELECT
    CASE
        WHEN CAST(strftime('%H', ts) AS INTEGER) BETWEEN  6 AND 11 THEN 'Morning  (06-11)'
        WHEN CAST(strftime('%H', ts) AS INTEGER) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
        WHEN CAST(strftime('%H', ts) AS INTEGER) BETWEEN 18 AND 22 THEN 'Evening  (18-22)'
        ELSE                                                             'Night    (23-05)'
    END                                        AS time_of_day,
    COUNT(*)                                   AS plays,
    ROUND(AVG(skipped)  * 100, 1)              AS skip_rate_pct,
    ROUND(AVG(shuffle)  * 100, 1)              AS shuffle_rate_pct,
    ROUND(AVG(CASE WHEN shuffle = 1 THEN skipped END) * 100, 1) AS skip_rate_when_shuffled,
    ROUND(AVG(CASE WHEN shuffle = 0 THEN skipped END) * 100, 1) AS skip_rate_when_not_shuffled
FROM plays
GROUP BY time_of_day
ORDER BY skip_rate_pct DESC;