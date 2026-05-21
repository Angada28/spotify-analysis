import os
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

DB_PATH = "db/spotify-info.db"
OUT_DIR = "output"

os.makedirs(OUT_DIR, exist_ok=True)


def get_con():
    return sqlite3.connect(DB_PATH)


def top_artists():
    sql = """
        SELECT artist_name, COUNT(*) AS plays
        FROM plays
        WHERE track_name IS NOT NULL
        GROUP BY artist_name
        ORDER BY plays DESC
        LIMIT 10
    """
    df = pd.read_sql(sql, get_con())
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(df["artist_name"][::-1], df["plays"][::-1])
    ax.set_xlabel("Play count")
    ax.set_title("Top 10 Artists by Play Count")
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    plt.tight_layout()
    fig.savefig(f"{OUT_DIR}/01_top_artists.png", dpi=150)
    plt.close(fig)
    print(f"Saved 01_top_artists.png\n{df.to_string(index=False)}\n")


def most_skipped():
    sql = """
        SELECT track_name || ' — ' || artist_name AS label, COUNT(*) AS times_skipped
        FROM plays
        WHERE skipped = 1
        GROUP BY track_name, artist_name
        ORDER BY times_skipped DESC
        LIMIT 10
    """
    df = pd.read_sql(sql, get_con())
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(df["label"][::-1], df["times_skipped"][::-1], color="tomato")
    ax.set_xlabel("Times skipped")
    ax.set_title("Top 10 Most-Skipped Tracks")
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    plt.tight_layout()
    fig.savefig(f"{OUT_DIR}/02_most_skipped.png", dpi=150)
    plt.close(fig)
    print(f"Saved 02_most_skipped.png\n{df.to_string(index=False)}\n")


def hourly_listening():
    sql = """
        SELECT CAST(strftime('%H', ts) AS INTEGER) AS hour, COUNT(*) AS plays
        FROM plays
        GROUP BY hour
        ORDER BY hour
    """
    df = pd.read_sql(sql, get_con())
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(df["hour"], df["plays"], width=0.8)
    ax.set_xlabel("Hour of day (UTC)")
    ax.set_ylabel("Play count")
    ax.set_title("Listening Activity by Hour of Day")
    ax.set_xticks(range(0, 24))
    plt.tight_layout()
    fig.savefig(f"{OUT_DIR}/03_hourly.png", dpi=150)
    plt.close(fig)
    print(f"Saved 03_hourly.png\n{df.to_string(index=False)}\n")


def skip_rate_by_artist():
    sql = """
        SELECT artist_name, COUNT(*) AS plays, ROUND(AVG(skipped) * 100, 1) AS skip_rate_pct
        FROM plays
        GROUP BY artist_name
        HAVING plays >= 20
        ORDER BY skip_rate_pct DESC
        LIMIT 15
    """
    df = pd.read_sql(sql, get_con())
    fig, ax = plt.subplots(figsize=(9, 6))
    bars = ax.barh(df["artist_name"][::-1], df["skip_rate_pct"][::-1], color="darkorange")
    ax.set_xlabel("Skip rate (%)")
    ax.set_title("Skip Rate by Artist (min 20 plays)")
    ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=8)
    plt.tight_layout()
    fig.savefig(f"{OUT_DIR}/04_skip_rate.png", dpi=150)
    plt.close(fig)
    print(f"Saved 04_skip_rate.png\n{df.to_string(index=False)}\n")


def platform_hours():
    sql = """
        SELECT
            CASE
                WHEN lower(platform) = 'windows'
                     OR platform LIKE 'Windows%' THEN 'Windows'
                WHEN lower(platform) = 'android'
                     OR platform LIKE 'Android%' THEN 'Android'
                WHEN platform LIKE 'web_player%'  THEN 'Web Player'
                WHEN platform LIKE 'Partner google cast%' THEN 'Cast Device'
                WHEN platform LIKE 'Partner android_tv%'  THEN 'Fire TV'
                WHEN lower(platform) = 'tizen'    THEN 'Samsung TV'
                ELSE platform
            END AS platform_group,
            COUNT(*) AS plays,
            ROUND(SUM(ms_played) / 3600000.0, 1) AS hours_listened
        FROM plays
        GROUP BY platform_group
        ORDER BY hours_listened DESC
    """
    df = pd.read_sql(sql, get_con())
    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.barh(df["platform_group"][::-1], df["hours_listened"][::-1], color="steelblue")
    ax.set_xlabel("Hours listened")
    ax.set_title("Listening Time by Platform")
    ax.bar_label(bars, fmt="%.1fh", padding=4, fontsize=9)
    ax.set_xlim(right=ax.get_xlim()[1] * 1.12)
    plt.tight_layout()
    fig.savefig(f"{OUT_DIR}/05_platforms.png", dpi=150)
    plt.close(fig)
    print(f"Saved 05_platforms.png\n{df.to_string(index=False)}\n")


def top_albums_per_artist():
    sql = """
        SELECT artist_name, album_name, plays
        FROM (
            SELECT artist_name, album_name, COUNT(*) AS plays,
                   RANK() OVER (PARTITION BY artist_name ORDER BY COUNT(*) DESC) AS rnk
            FROM plays
            GROUP BY artist_name, album_name
        )
        WHERE rnk = 1
        ORDER BY plays DESC
        LIMIT 15
    """
    df = pd.read_sql(sql, get_con())
    df["label"] = df["album_name"] + "\n(" + df["artist_name"] + ")"
    fig, ax = plt.subplots(figsize=(9, 7))
    ax.barh(df["label"][::-1], df["plays"][::-1], color="steelblue")
    ax.set_xlabel("Play count")
    ax.set_title("Most-Played Album per Artist (top 15)")
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    plt.tight_layout()
    fig.savefig(f"{OUT_DIR}/06_top_albums.png", dpi=150)
    plt.close(fig)
    print(f"Saved 06_top_albums.png\n{df.to_string(index=False)}\n")


if __name__ == "__main__":
    top_artists()
    most_skipped()
    hourly_listening()
    skip_rate_by_artist()
    platform_hours()
    top_albums_per_artist()
    print(f"All charts saved to {OUT_DIR}/")
