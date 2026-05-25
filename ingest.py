import glob
import json
import os
import sqlite3

DB_PATH = "db/spotify-info.db"
DATA_GLOB = "data/my_spotify_data/Streaming_History_Audio_*.json"

SAMPLE_DB_PATH = "db/spotify-sample.db"
SAMPLE_DATA_GLOB = "data/StreamingHistory_music_0.json"

CREATE_PLAYS = """
CREATE TABLE IF NOT EXISTS plays (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    ts                    TEXT,
    platform              TEXT,
    ms_played             INTEGER,
    conn_country          TEXT,
    track_name            TEXT,
    artist_name           TEXT,
    album_name            TEXT,
    spotify_track_uri     TEXT,
    reason_start          TEXT,
    reason_end            TEXT,
    shuffle               INTEGER,
    skipped               INTEGER,
    offline               INTEGER,
    incognito_mode        INTEGER
)
"""

# Unique index lets INSERT OR IGNORE skip rows already loaded (idempotent re-runs).
# Partial (WHERE spotify_track_uri IS NOT NULL) because SQLite treats NULLs as
# distinct in unique constraints, which would allow unlimited null-URI duplicates.
CREATE_DEDUP_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_plays_dedup
ON plays (ts, spotify_track_uri)
WHERE spotify_track_uri IS NOT NULL
"""

INSERT_PLAY = """
INSERT OR IGNORE INTO plays (
    ts, platform, ms_played, conn_country,
    track_name, artist_name, album_name, spotify_track_uri,
    reason_start, reason_end, shuffle, skipped, offline, incognito_mode
) VALUES (
    :ts, :platform, :ms_played, :conn_country,
    :track_name, :artist_name, :album_name, :spotify_track_uri,
    :reason_start, :reason_end, :shuffle, :skipped, :offline, :incognito_mode
)
"""


def load_files(data_glob=None):
    if data_glob is None:
        data_glob = DATA_GLOB
    files = sorted(glob.glob(data_glob))
    if not files:
        raise FileNotFoundError(f"No files matched: {data_glob}")
    print(f"Found {len(files)} file(s): {[f.split('/')[-1] for f in files]}")

    rows = []
    seen = set()        # dedup key: (ts, spotify_track_uri)
    skipped_null = 0    # non-music entries (podcasts, videos)
    skipped_zero = 0    # ms_played == 0 (app opens that never played)
    skipped_dup = 0     # duplicate events in the source files

    for path in files:
        entries = json.load(open(path, encoding="utf-8"))
        for e in entries:
            if e.get("master_metadata_track_name") is None:
                skipped_null += 1
                continue
            if not e.get("ms_played"):
                skipped_zero += 1
                continue

            key = (e["ts"], e.get("spotify_track_uri"))
            if key in seen:
                skipped_dup += 1
                continue
            seen.add(key)

            rows.append({
                "ts":                 e["ts"],
                "platform":           e.get("platform"),
                "ms_played":          e.get("ms_played"),
                "conn_country":       e.get("conn_country"),
                "track_name":         e["master_metadata_track_name"],
                "artist_name":        e.get("master_metadata_album_artist_name"),
                "album_name":         e.get("master_metadata_album_album_name"),
                "spotify_track_uri":  e.get("spotify_track_uri"),
                "reason_start":       e.get("reason_start"),
                "reason_end":         e.get("reason_end"),
                "shuffle":            int(bool(e.get("shuffle"))),
                "skipped":            int(bool(e.get("skipped"))),
                "offline":            int(bool(e.get("offline"))),
                "incognito_mode":     int(bool(e.get("incognito_mode"))),
            })

    print(f"  Skipped {skipped_null} non-music entries (podcasts/video)")
    print(f"  Skipped {skipped_zero} zero-play entries (ms_played = 0)")
    print(f"  Skipped {skipped_dup} duplicate events in source files")
    return rows


def main(db_path=None, data_glob=None):
    if db_path is None:
        db_path = DB_PATH
    rows = load_files(data_glob)
    print(f"Rows to insert: {len(rows)}")

    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute(CREATE_PLAYS)
    con.execute(CREATE_DEDUP_INDEX)
    before = con.execute("SELECT COUNT(*) FROM plays").fetchone()[0]
    con.executemany(INSERT_PLAY, rows)
    con.commit()
    after = con.execute("SELECT COUNT(*) FROM plays").fetchone()[0]
    con.close()

    inserted = after - before
    ignored = len(rows) - inserted
    print(f"Inserted {inserted:,} new rows into {db_path}")
    if ignored:
        print(f"Ignored {ignored:,} rows already present (idempotent re-run)")


if __name__ == "__main__":
    main()
