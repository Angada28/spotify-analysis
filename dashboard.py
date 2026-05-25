import os
import re
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

REAL_DB_PATH   = "db/spotify-info.db"
SAMPLE_DB_PATH = "db/spotify-sample.db"

st.set_page_config(page_title="Spotify Listening History", layout="wide")
st.title("Spotify Listening History")


@st.cache_data
def run_query(sql, db_path, params=None):
    con = sqlite3.connect(db_path)
    df = pd.read_sql(sql, con, params=params)
    con.close()
    return df


@st.cache_data
def load_queries(path):
    """Parse a .sql file into {name: sql} by splitting on '-- N. Title' headers."""
    with open(path) as f:
        text = f.read()
    queries = {}
    for block in re.split(r'(?m)^(?=-- \d+\.)', text):
        block = block.strip()
        if not block or not re.match(r'-- \d+\.', block):
            continue
        lines = block.splitlines()
        name = re.sub(r'^-- \d+\.\s*', '', lines[0]).strip()
        sql_lines = []
        past_header = False
        for line in lines[1:]:
            if not past_header and line.strip().startswith('--'):
                continue
            past_header = True
            sql_lines.append(line)
        sql = '\n'.join(sql_lines).strip().rstrip(';').strip()
        if sql:
            queries[name] = sql
    return queries


def date_filtered_queries(path, start_ts, end_ts):
    """Load queries from path and prepend a date-filtered plays CTE to each."""
    raw = load_queries(path)
    cte = (
        f"WITH plays AS (\n"
        f"    SELECT * FROM plays WHERE ts >= '{start_ts}' AND ts < '{end_ts}'\n"
        f")"
    )
    result = {}
    for name, sql in raw.items():
        stripped = sql.lstrip()
        if stripped.upper().startswith("WITH "):
            result[name] = cte + ",\n" + stripped[len("WITH "):].lstrip()
        else:
            result[name] = cte + "\n" + stripped
    return result


# --- Sidebar ---
st.sidebar.header("Filters")
db_path = SAMPLE_DB_PATH if os.environ.get("SPOTIFY_DATA_SOURCE") == "sample" else REAL_DB_PATH

if not os.path.exists(db_path):
    hint = "python main.py ingest --sample" if db_path == SAMPLE_DB_PATH else "python main.py ingest"
    st.warning(f"`{db_path}` not found. Run `{hint}` first.")
    st.stop()

year_range = st.sidebar.slider("Year range", 2020, 2026, (2020, 2026))
min_plays  = st.sidebar.number_input("Min plays (skip rate chart)", min_value=5, value=20, step=5)
start_ts   = f"{year_range[0]}-01-01T00:00:00Z"
end_ts     = f"{year_range[1] + 1}-01-01T00:00:00Z"


tab1, tab2, tab3 = st.tabs(["Overview", "Queries", "Advanced"])


# ── TAB 1: Overview (date-filtered inline queries) ─────────────────────────
with tab1:
    st.subheader("Monthly Listening Trend")
    monthly = run_query(
        "SELECT strftime('%Y-%m', ts) AS month, COUNT(*) AS plays "
        "FROM plays WHERE ts >= ? AND ts < ? GROUP BY month ORDER BY month",
        db_path, (start_ts, end_ts),
    )
    fig_trend = px.line(monthly, x="month", y="plays",
                        labels={"month": "Month", "plays": "Plays"}, markers=True)
    fig_trend.update_layout(hovermode="x unified", margin=dict(t=20))
    st.plotly_chart(fig_trend, use_container_width=True, key="tab1_trend")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top 10 Artists")
        artists = run_query(
            "SELECT artist_name, COUNT(*) AS plays FROM plays "
            "WHERE track_name IS NOT NULL AND ts >= ? AND ts < ? "
            "GROUP BY artist_name ORDER BY plays DESC LIMIT 10",
            db_path, (start_ts, end_ts),
        )
        fig = px.bar(artists[::-1].reset_index(drop=True), x="plays", y="artist_name",
                     orientation="h", labels={"plays": "Plays", "artist_name": ""})
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="tab1_top_artists")

    with col2:
        st.subheader("Top 10 Most-Skipped Tracks")
        skipped = run_query(
            "SELECT track_name || ' — ' || artist_name AS label, COUNT(*) AS times_skipped "
            "FROM plays WHERE skipped = 1 AND ts >= ? AND ts < ? "
            "GROUP BY track_name, artist_name ORDER BY times_skipped DESC LIMIT 10",
            db_path, (start_ts, end_ts),
        )
        fig = px.bar(skipped[::-1].reset_index(drop=True), x="times_skipped", y="label",
                     orientation="h", labels={"times_skipped": "Times skipped", "label": ""},
                     color_discrete_sequence=["tomato"])
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="tab1_top_skipped")

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Listening Heatmap: Hour × Day")
        heatmap_df = run_query(
            "SELECT CAST(strftime('%H', ts) AS INTEGER) AS hour, "
            "       CAST(strftime('%w', ts) AS INTEGER) AS dow, "
            "       COUNT(*) AS plays "
            "FROM plays WHERE ts >= ? AND ts < ? GROUP BY hour, dow",
            db_path, (start_ts, end_ts),
        )
        pivot = (heatmap_df.pivot(index="hour", columns="dow", values="plays")
                 .reindex(index=range(24), columns=range(7)).fillna(0))
        dow_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        fig_heat = go.Figure(go.Heatmap(
            z=pivot.values, x=dow_labels, y=[f"{h:02d}:00" for h in range(24)],
            colorscale="Blues",
            hovertemplate="Day: %{x}<br>Hour: %{y}<br>Plays: %{z}<extra></extra>",
        ))
        fig_heat.update_layout(yaxis=dict(autorange="reversed"), margin=dict(t=20), height=500)
        st.plotly_chart(fig_heat, use_container_width=True, key="tab1_heatmap")

    with col4:
        st.subheader("Listening by Hour of Day")
        hourly = run_query(
            "SELECT CAST(strftime('%H', ts) AS INTEGER) AS hour, COUNT(*) AS plays "
            "FROM plays WHERE ts >= ? AND ts < ? GROUP BY hour ORDER BY hour",
            db_path, (start_ts, end_ts),
        )
        fig = px.bar(hourly, x="hour", y="plays", labels={"hour": "Hour (UTC)", "plays": "Plays"})
        fig.update_layout(xaxis=dict(dtick=1), margin=dict(t=20), height=500)
        st.plotly_chart(fig, use_container_width=True, key="tab1_by_hour")

    col5, col6 = st.columns(2)
    with col5:
        st.subheader(f"Skip Rate by Artist (min {min_plays} plays)")
        skip_rate = run_query(
            "SELECT artist_name, COUNT(*) AS plays, "
            "       ROUND(AVG(skipped) * 100, 1) AS skip_rate_pct "
            "FROM plays WHERE ts >= ? AND ts < ? "
            "GROUP BY artist_name HAVING plays >= ? "
            "ORDER BY skip_rate_pct DESC LIMIT 15",
            db_path, (start_ts, end_ts, min_plays),
        )
        fig = px.bar(skip_rate[::-1].reset_index(drop=True), x="skip_rate_pct", y="artist_name",
                     orientation="h", labels={"skip_rate_pct": "Skip rate (%)", "artist_name": ""},
                     color_discrete_sequence=["darkorange"])
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="tab1_skip_rate")

    with col6:
        st.subheader("Listening Time by Platform")
        platforms = run_query(
            "SELECT CASE "
            "  WHEN lower(platform) = 'windows' OR platform LIKE 'Windows%' THEN 'Windows' "
            "  WHEN lower(platform) = 'android' OR platform LIKE 'Android%' THEN 'Android' "
            "  WHEN platform LIKE 'web_player%' THEN 'Web Player' "
            "  WHEN platform LIKE 'Partner google cast%' THEN 'Cast Device' "
            "  WHEN platform LIKE 'Partner android_tv%' THEN 'Fire TV' "
            "  WHEN lower(platform) = 'tizen' THEN 'Samsung TV' "
            "  ELSE platform END AS platform_group, "
            "ROUND(SUM(ms_played) / 3600000.0, 1) AS hours_listened "
            "FROM plays WHERE ts >= ? AND ts < ? "
            "GROUP BY platform_group ORDER BY hours_listened DESC",
            db_path, (start_ts, end_ts),
        )
        fig = px.bar(platforms[::-1].reset_index(drop=True), x="hours_listened",
                     y="platform_group", orientation="h",
                     labels={"hours_listened": "Hours listened", "platform_group": ""})
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="tab1_by_platform")

    st.subheader("Most-Played Album per Artist (top 15)")
    albums = run_query(
        "SELECT artist_name, album_name, plays FROM ("
        "  SELECT artist_name, album_name, COUNT(*) AS plays, "
        "         RANK() OVER (PARTITION BY artist_name ORDER BY COUNT(*) DESC) AS rnk "
        "  FROM plays WHERE ts >= ? AND ts < ? "
        "  GROUP BY artist_name, album_name"
        ") WHERE rnk = 1 ORDER BY plays DESC LIMIT 15",
        db_path, (start_ts, end_ts),
    )
    albums["label"] = albums["album_name"] + " (" + albums["artist_name"] + ")"
    fig = px.bar(albums[::-1].reset_index(drop=True), x="plays", y="label", orientation="h",
                 labels={"plays": "Plays", "label": ""},
                 color_discrete_sequence=["steelblue"])
    fig.update_layout(margin=dict(t=20), height=500)
    st.plotly_chart(fig, use_container_width=True, key="tab1_top_albums")


# ── TAB 2: Queries (powered by queries.sql, full dataset) ──────────────────
with tab2:
    q = date_filtered_queries("queries.sql", start_ts, end_ts)

    st.subheader("Overall Listening Summary")
    summary = run_query(q["Overall listening summary"], db_path)
    row = summary.iloc[0]
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Plays",    f"{int(row['total_plays']):,}")
    c2.metric("Total Hours",    f"{row['total_hours']:,.0f}")
    c3.metric("Unique Artists", f"{int(row['unique_artists']):,}")
    c4.metric("Unique Tracks",  f"{int(row['unique_tracks']):,}")
    c5.metric("Skip Rate",      f"{row['overall_skip_rate_pct']}%")
    c6.metric("Shuffle Rate",   f"{row['overall_shuffle_rate_pct']}%")

    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top 10 Artists by Play Count")
        df = run_query(q["Top 10 artists by play count"], db_path)
        fig = px.bar(df[::-1].reset_index(drop=True), x="plays", y="artist_name",
                     orientation="h", labels={"plays": "Plays", "artist_name": ""})
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="top_artists")

    with col2:
        st.subheader("Top 10 Most-Skipped Tracks")
        df = run_query(q["Top 10 most-skipped tracks"], db_path)
        df["label"] = df["track_name"] + " — " + df["artist_name"]
        fig = px.bar(df[::-1].reset_index(drop=True), x="times_skipped", y="label",
                     orientation="h", labels={"times_skipped": "Times skipped", "label": ""},
                     color_discrete_sequence=["tomato"])
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="top_skipped")

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Listening by Hour of Day")
        df = run_query(q["Listening by hour of day"], db_path)
        fig = px.bar(df, x="hour", y="plays", labels={"hour": "Hour (UTC)", "plays": "Plays"})
        fig.update_layout(xaxis=dict(dtick=1), margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="by_hour")

    with col4:
        st.subheader("Skip Rate by Artist (min 20 plays)")
        df = run_query(q["Skip rate by artist (min 20 plays to filter noise)"], db_path)
        fig = px.bar(df[::-1].reset_index(drop=True), x="skip_rate_pct", y="artist_name",
                     orientation="h", labels={"skip_rate_pct": "Skip rate (%)", "artist_name": ""},
                     color_discrete_sequence=["darkorange"])
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="skip_rate_artist")

    col5, col6 = st.columns(2)
    with col5:
        st.subheader("Listening Time by Platform")
        df = run_query(q["Listening time by platform (in hours)"], db_path)
        fig = px.bar(df[::-1].reset_index(drop=True), x="hours_listened", y="platform",
                     orientation="h", labels={"hours_listened": "Hours listened", "platform": ""})
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="by_platform")

    with col6:
        st.subheader("Most-Played Album per Artist")
        df = run_query(q["Most-played album per artist"], db_path)
        df["label"] = df["album_name"] + " (" + df["artist_name"] + ")"
        fig = px.bar(df[::-1].reset_index(drop=True), x="plays", y="label",
                     orientation="h", labels={"plays": "Plays", "label": ""},
                     color_discrete_sequence=["steelblue"])
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="top_albums")

    st.divider()

    col7, col8 = st.columns(2)
    with col7:
        st.subheader("Top 10 Tracks by Play Count")
        df = run_query(q["Top 10 tracks by play count"], db_path)
        st.dataframe(df, use_container_width=True, hide_index=True)

    with col8:
        st.subheader("Average Completion Rate by Artist")
        df = run_query(
            q["Average completion rate by artist (how much of each track you actually hear)"],
            db_path,
        )
        st.dataframe(df, use_container_width=True, hide_index=True)


# ── TAB 3: Advanced (powered by queries_advanced.sql, full dataset) ────────
with tab3:
    q_adv = date_filtered_queries("queries_advanced.sql", start_ts, end_ts)

    st.subheader("Cumulative Hours Listened Over Time")
    df = run_query(q_adv["Running cumulative hours listened over time"], db_path)
    fig = px.line(df, x="month", y="cumulative_hours",
                  labels={"month": "Month", "cumulative_hours": "Cumulative Hours"},
                  markers=False)
    fig.update_layout(hovermode="x unified", margin=dict(t=20))
    st.plotly_chart(fig, use_container_width=True, key="cumulative_hours")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("New Artist Discovery Rate per Month")
        df = run_query(q_adv["New artist discovery rate per month"], db_path)
        fig = px.bar(df, x="month", y="new_artists_discovered",
                     labels={"month": "Month", "new_artists_discovered": "New Artists Discovered"})
        fig.update_layout(margin=dict(t=20))
        st.plotly_chart(fig, use_container_width=True, key="new_artists")

    with col2:
        st.subheader("Year-over-Year Listening Growth")
        df = run_query(q_adv["Year-over-year listening growth"], db_path)
        st.dataframe(df, use_container_width=True, hide_index=True)

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Top 3 Artists per Year")
        df = run_query(q_adv["Top 3 artists per year"], db_path)
        st.dataframe(df, use_container_width=True, hide_index=True)

    with col4:
        st.subheader("Listening Streaks (Top 10 Longest)")
        df = run_query(
            q_adv["Listening streaks - longest consecutive days with at least one play"],
            db_path,
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

    col5, col6 = st.columns(2)
    with col5:
        st.subheader("Artist Percentile Ranking")
        df = run_query(q_adv["Artist percentile ranking by play count"], db_path)
        st.dataframe(df, use_container_width=True, hide_index=True)

    with col6:
        st.subheader("Skip Rate by Time of Day & Shuffle Mode")
        df = run_query(
            q_adv["Skip rate correlation with shuffle mode and time of day"],
            db_path,
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()

    col7, col8 = st.columns(2)
    with col7:
        st.subheader("Most-Played Track per Month")
        df = run_query(q_adv["Most-played track per month"], db_path)
        st.dataframe(df, use_container_width=True, hide_index=True, height=400)

    with col8:
        st.subheader("Repeat Listening (3+ Plays in One Day)")
        df = run_query(
            q_adv["Repeat listening - tracks played 3+ times in a single day"],
            db_path,
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
