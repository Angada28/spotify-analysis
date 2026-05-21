import sqlite3

import pandas as pd

DB_PATH = "db/spotify-info.db"

COLUMNS = [
    "ts", "platform", "ms_played", "conn_country",
    "track_name", "artist_name", "album_name",
    "spotify_track_uri", "reason_start", "reason_end",
    "shuffle", "skipped", "offline", "incognito_mode",
]


def section(title):
    print(f"\n{'='*55}")
    print(f"  {title}")
    print(f"{'='*55}")


def run(con, sql, params=None):
    return pd.read_sql(sql, con, params=params)


def check_overview(con):
    section("Overview")
    total = con.execute("SELECT COUNT(*) FROM plays").fetchone()[0]
    date_range = con.execute("SELECT MIN(ts), MAX(ts) FROM plays").fetchone()
    print(f"  Total rows      : {total:,}")
    print(f"  Earliest play   : {date_range[0]}")
    print(f"  Latest play     : {date_range[1]}")

    years = run(con, "SELECT strftime('%Y', ts) AS year, COUNT(*) AS plays FROM plays GROUP BY year ORDER BY year")
    print("\n  Plays per year:")
    for _, row in years.iterrows():
        print(f"    {row['year']}  {row['plays']:>6,}")


def check_nulls(con):
    section("Null Rates per Column")
    total = con.execute("SELECT COUNT(*) FROM plays").fetchone()[0]
    rows = []
    for col in COLUMNS:
        null_count = con.execute(f"SELECT COUNT(*) FROM plays WHERE {col} IS NULL").fetchone()[0]
        rows.append({"column": col, "nulls": null_count, "pct": round(null_count * 100 / total, 1)})
    df = pd.DataFrame(rows)
    flagged = df[df["nulls"] > 0]
    if flagged.empty:
        print("  All columns fully populated.")
    else:
        for _, row in flagged.iterrows():
            flag = "  [WARN]" if row["pct"] > 5 else "  [info]"
            print(f"{flag} {row['column']:<25} {row['nulls']:>6,} nulls  ({row['pct']}%)")


def check_duplicates(con):
    section("Duplicate Detection")
    total = con.execute("SELECT COUNT(*) FROM plays").fetchone()[0]

    exact_dups = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT ts, spotify_track_uri, ms_played, track_name
            FROM plays
            GROUP BY ts, spotify_track_uri, ms_played, track_name
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    print(f"  Duplicate (ts, uri, ms, track) groups : {exact_dups}")

    same_ts_uri = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT ts, spotify_track_uri
            FROM plays
            WHERE spotify_track_uri IS NOT NULL
            GROUP BY ts, spotify_track_uri
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    print(f"  Same (ts, spotify_track_uri) groups   : {same_ts_uri}")

    if exact_dups == 0 and same_ts_uri == 0:
        print("  No duplicates found — ingest is clean.")


def check_value_ranges(con):
    section("Value Range Checks")

    stats = run(con, """
        SELECT
            MIN(ms_played)   AS min_ms,
            MAX(ms_played)   AS max_ms,
            AVG(ms_played)   AS avg_ms,
            COUNT(CASE WHEN ms_played <= 0     THEN 1 END) AS zero_or_neg,
            COUNT(CASE WHEN ms_played > 3600000 THEN 1 END) AS over_one_hour
        FROM plays
    """)
    r = stats.iloc[0]
    print(f"  ms_played  min={int(r['min_ms']):,}  max={int(r['max_ms']):,}  avg={int(r['avg_ms']):,}")
    if r["zero_or_neg"] > 0:
        print(f"  [WARN] {int(r['zero_or_neg'])} rows with ms_played <= 0")
    if r["over_one_hour"] > 0:
        print(f"  [info] {int(r['over_one_hour'])} rows with ms_played > 1 hour (long tracks or podcasts)")

    invalid_ts = con.execute("""
        SELECT COUNT(*) FROM plays
        WHERE ts NOT GLOB '????-??-??T??:??:??Z'
    """).fetchone()[0]
    if invalid_ts > 0:
        print(f"  [WARN] {invalid_ts} rows with malformed timestamp")
    else:
        print("  All timestamps match expected ISO 8601 format.")

    bad_flags = con.execute("""
        SELECT COUNT(*) FROM plays
        WHERE shuffle NOT IN (0,1)
           OR skipped NOT IN (0,1)
           OR offline NOT IN (0,1)
           OR incognito_mode NOT IN (0,1)
    """).fetchone()[0]
    if bad_flags > 0:
        print(f"  [WARN] {bad_flags} rows with boolean flag outside 0/1")
    else:
        print("  All boolean flags are valid (0 or 1).")


def check_continuity(con):
    section("Date Continuity (gap detection)")
    gaps = run(con, """
        WITH months AS (
            SELECT DISTINCT strftime('%Y-%m', ts) AS month
            FROM plays
        ),
        ordered AS (
            SELECT month,
                   LAG(month) OVER (ORDER BY month) AS prev_month
            FROM months
        )
        SELECT month, prev_month
        FROM ordered
        WHERE prev_month IS NOT NULL
          AND strftime('%Y-%m', date(month || '-01', '-1 month')) != prev_month
        ORDER BY month
    """)
    if gaps.empty:
        print("  No gaps in monthly coverage.")
    else:
        print(f"  [WARN] {len(gaps)} gap(s) found:")
        for _, row in gaps.iterrows():
            print(f"    Missing months between {row['prev_month']} and {row['month']}")


def check_platform_health(con):
    section("Platform Distribution")
    df = run(con, """
        SELECT platform, COUNT(*) AS plays
        FROM plays
        GROUP BY platform
        ORDER BY plays DESC
    """)
    total = df["plays"].sum()
    for _, row in df.iterrows():
        pct = round(row["plays"] * 100 / total, 1)
        print(f"  {row['platform']:<55} {row['plays']:>6,}  ({pct}%)")


def main():
    print("\nSpotify Data Quality Report")
    con = sqlite3.connect(DB_PATH)

    check_overview(con)
    check_nulls(con)
    check_duplicates(con)
    check_value_ranges(con)
    check_continuity(con)
    check_platform_health(con)

    print(f"\n{'='*55}")
    print("  Report complete.")
    print(f"{'='*55}\n")
    con.close()


if __name__ == "__main__":
    main()
