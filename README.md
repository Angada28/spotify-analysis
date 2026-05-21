# Spotify Listening History Analysis

A Python + SQLite pipeline that turns your Spotify streaming history into charts and an interactive dashboard. Built as a hands-on Python and SQL practice project using real-shaped data.

## Features

**Static charts** (saved to `output/` as PNGs):
- Top 10 artists by play count
- Top 10 most-skipped tracks
- Listening activity by hour of day
- Skip rate by artist
- Hours listened by platform
- Most-played album per artist

**Interactive Streamlit dashboard** with three tabs:
- **Overview** — date-filtered charts: monthly trend, heatmap, top artists, skip rates, platform breakdown
- **Queries** — full-dataset metrics powered by `queries.sql` (summary stats, top tracks, completion rates)
- **Advanced** — window function queries from `queries_advanced.sql`: cumulative hours, discovery rate, YoY growth, listening streaks, repeat listening

**Data quality report** — checks nulls, duplicates, value ranges, timestamp validity, and monthly continuity gaps.

## Quickstart

### Option A — Use sample data (no Spotify account needed)

```bash
pip install -r requirements.txt
python scripts/generate_sample_data.py   # creates data/StreamingHistory_music_0.json
python main.py ingest --sample           # loads it into db/spotify-sample.db
python main.py visualize                 # saves PNGs to output/
streamlit run dashboard.py               # open http://localhost:8501
```

Or use the interactive launcher, which handles ingest automatically:

```bash
python run.py   # prompts: real data or sample data, then launches dashboard
```

### Option B — Use your real Spotify data

1. Request your data: Spotify → Account → Privacy settings → Download your data (select "Extended streaming history")
2. Unzip and place the `Streaming_History_Audio_*.json` files in `data/my_spotify_data/`
3. Run the pipeline:

```bash
pip install -r requirements.txt
python main.py ingest      # loads JSON into db/spotify-info.db (~76k rows for 6 years)
python main.py visualize   # generates static PNGs
streamlit run dashboard.py
```

## Pipeline commands

```bash
python main.py                   # full run: ingest + visualize
python main.py ingest            # load real JSON → db/spotify-info.db
python main.py ingest --sample   # load sample JSON → db/spotify-sample.db
python main.py visualize         # generate static PNGs to output/
python main.py quality           # run data quality report
```

## Tests

```bash
pytest tests/ -v
```

## Project structure

```
main.py                    # pipeline orchestrator
run.py                     # interactive launcher (real vs sample, auto-ingest, opens dashboard)
ingest.py                  # loads JSON into SQLite plays table (idempotent)
visualize.py               # generates static PNGs
dashboard.py               # Streamlit + Plotly interactive dashboard
quality.py                 # data quality report
queries.sql                # starter SQL queries
queries_advanced.sql       # advanced SQL: CTEs, window functions, streaks
scripts/
  generate_sample_data.py  # generates ~1k fake play events
tests/
  test_ingest.py
data/
  StreamingHistory_music_0.json   # sample data (committed)
  my_spotify_data/                # real Spotify export (gitignored)
db/                               # SQLite databases (gitignored)
output/                           # generated chart PNGs (gitignored)
```

## Design decisions

**SQLite over a server database** — the dataset is a single user's play history, so there's no need for a server process. SQLite is a single file, requires no setup, and is fast enough for hundreds of thousands of rows. The whole pipeline works on a fresh clone with no infrastructure.

**Idempotent ingest** — re-running `python main.py ingest` never creates duplicates. A unique index on `(ts, spotify_track_uri)` lets SQLite silently skip rows already present via `INSERT OR IGNORE`, so you can safely add new export files and re-run without wiping the database first.

**Static charts + interactive dashboard as separate outputs** — matplotlib PNGs are useful for quick sharing (drop them in a doc or PR), while the Streamlit dashboard is better for exploration with filters. Keeping them separate means neither is a dependency of the other.

**Standalone scripts instead of a package** — each `.py` file can be read and understood on its own without tracing through `__init__.py` files or import trees. It also makes it easy to run individual steps directly (`python ingest.py`, `python visualize.py`).

**Sample data generator** — lets anyone try the full pipeline without having a Spotify account or waiting for a data export (which can take a few days). The generated data has realistic field names and value distributions so the SQL and charts behave the same way as with real data.

## Tech stack

- **Python** — pandas, matplotlib, plotly, streamlit
- **SQLite** — single-file database, no server needed
- **pytest** — unit tests for ingest logic
