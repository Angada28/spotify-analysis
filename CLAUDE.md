# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

A Spotify listening history analysis project. The goal is hands-on Python and SQL practice using real-shaped data. The database is **SQLite** (not DuckDB or Postgres) — keep it that way.

## Setup

```bash
pip install -r requirements.txt
```

## Running the pipeline

```bash
# Full pipeline: ingest JSON → generate static charts
python main.py

# Individual steps
python main.py ingest      # load JSON into SQLite (idempotent)
python main.py visualize   # generate static PNGs to output/
python main.py quality     # run data quality report

# Interactive Streamlit dashboard
streamlit run dashboard.py

# Tests
pytest tests/ -v
```

## Regenerating sample data

```bash
python scripts/generate_sample_data.py
```

Run from the project root. Overwrites `data/StreamingHistory_music_0.json` and `data/Playlist1.json`.

## File layout

```
main.py                    # pipeline orchestrator (ingest + visualize + quality)
ingest.py                  # loads JSON into SQLite plays table (idempotent)
visualize.py               # generates static PNGs to output/
dashboard.py               # Streamlit + Plotly interactive dashboard
quality.py                 # data quality report (nulls, dupes, ranges, gaps)
queries.sql                # starter SQL queries
queries_advanced.sql       # advanced SQL: CTEs, window functions, streaks
conftest.py                # empty — lets pytest find project root for imports
tests/
  test_ingest.py           # unit tests for load_files() logic
scripts/
  generate_sample_data.py  # generates fake Spotify export data
db/spotify-info.db         # SQLite database (real data, ~76k rows)
data/my_spotify_data/      # real Spotify export JSONs (2020–2026)
output/                    # generated chart PNGs
```

## Data shape

**`Streaming_History_Audio_*.json`** — array of play events, key fields:
- `ts` — ISO 8601 timestamp (UTC)
- `ms_played` — milliseconds listened
- `master_metadata_track_name`, `master_metadata_album_artist_name`, `master_metadata_album_album_name`
- `skipped` (bool), `shuffle` (bool), `platform`, `conn_country`

## Architecture

Scripts are standalone `.py` files, not a package. `main.py` imports `ingest.main`, `quality.main`, and the chart functions from `visualize` directly — no `__init__.py` needed. `dashboard.py` is always run via `streamlit run` and queries SQLite directly using `pd.read_sql`. `conftest.py` at the root ensures pytest adds the project root to `sys.path` so tests can import `ingest`.
