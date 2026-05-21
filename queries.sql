-- 1. Top 10 artists by play count
SELECT
    artist_name,
    COUNT(*) AS plays
FROM plays
WHERE track_name IS NOT NULL
GROUP BY artist_name
ORDER BY plays DESC
LIMIT 10;


-- 2. Top 10 most-skipped tracks
SELECT
    track_name,
    artist_name,
    COUNT(*) AS times_skipped
FROM plays
WHERE skipped = 1
GROUP BY track_name, artist_name
ORDER BY times_skipped DESC
LIMIT 10;


-- 3. Listening by hour of day
SELECT
    CAST(strftime('%H', ts) AS INTEGER) AS hour,
    COUNT(*) AS plays
FROM plays
GROUP BY hour
ORDER BY hour;


-- 4. Most-played album per artist
SELECT
    artist_name,
    album_name,
    plays
FROM (
    SELECT
        artist_name,
        album_name,
        COUNT(*) AS plays,
        RANK() OVER (PARTITION BY artist_name ORDER BY COUNT(*) DESC) AS rnk
    FROM plays
    GROUP BY artist_name, album_name
)
WHERE rnk = 1
ORDER BY plays DESC
LIMIT 20;


-- 5. Skip rate by artist (min 20 plays to filter noise)
SELECT
    artist_name,
    COUNT(*) AS plays,
    ROUND(AVG(skipped) * 100, 1) AS skip_rate_pct
FROM plays
GROUP BY artist_name
HAVING plays >= 20
ORDER BY skip_rate_pct DESC
LIMIT 15;


-- 6. Listening time by platform (in hours)
SELECT
    platform,
    COUNT(*) AS plays,
    ROUND(SUM(ms_played) / 3600000.0, 1) AS hours_listened
FROM plays
GROUP BY platform
ORDER BY hours_listened DESC;


-- 7. Overall listening summary
SELECT
    COUNT(*)                                             AS total_plays,
    ROUND(SUM(ms_played) / 3600000.0, 1)                AS total_hours,
    COUNT(DISTINCT artist_name)                          AS unique_artists,
    COUNT(DISTINCT track_name || '|' || artist_name)    AS unique_tracks,
    ROUND(AVG(skipped)  * 100, 1)                       AS overall_skip_rate_pct,
    ROUND(AVG(shuffle)  * 100, 1)                       AS overall_shuffle_rate_pct
FROM plays
WHERE track_name IS NOT NULL;


-- 8. Top 10 tracks by play count
SELECT
    track_name,
    artist_name,
    COUNT(*)                                    AS plays,
    ROUND(SUM(ms_played) / 3600000.0, 2)        AS hours_listened,
    ROUND(AVG(skipped) * 100, 1)                AS skip_rate_pct
FROM plays
WHERE track_name IS NOT NULL
GROUP BY track_name, artist_name
ORDER BY plays DESC
LIMIT 10;


-- 9. Average completion rate by artist (how much of each track you actually hear)
--    ms_played / 30000 gives fraction assuming ~30-second average track length proxy;
--    Spotify doesn't export track duration, so completion is capped at 100%.
--    Artists with higher pct = you listen all the way through more often.
SELECT
    artist_name,
    COUNT(*)                                                        AS plays,
    ROUND(AVG(ms_played) / 1000.0, 1)                              AS avg_seconds_played,
    ROUND(AVG(CASE WHEN skipped = 0 THEN ms_played END) / 1000.0, 1) AS avg_sec_non_skipped
FROM plays
WHERE track_name IS NOT NULL
GROUP BY artist_name
HAVING plays >= 20
ORDER BY avg_sec_non_skipped DESC
LIMIT 15;
