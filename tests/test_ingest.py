import json
import pytest
import ingest


def write_fixture(tmp_path, entries):
    """Write a list of Spotify-shaped dicts to a temp JSON file."""
    f = tmp_path / "Streaming_History_Audio_test.json"
    f.write_text(json.dumps(entries))
    return str(tmp_path / "*.json")


def make_entry(**overrides):
    """Return a minimal valid streaming event; override any field via kwargs."""
    base = {
        "ts": "2024-01-01T12:00:00Z",
        "platform": "android",
        "ms_played": 180000,
        "conn_country": "CA",
        "master_metadata_track_name": "Test Track",
        "master_metadata_album_artist_name": "Test Artist",
        "master_metadata_album_album_name": "Test Album",
        "spotify_track_uri": "spotify:track:abc123",
        "reason_start": "clickrow",
        "reason_end": "trackdone",
        "shuffle": False,
        "skipped": False,
        "offline": False,
        "incognito_mode": False,
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_valid_entry_is_loaded(tmp_path, monkeypatch):
    glob = write_fixture(tmp_path, [make_entry()])
    monkeypatch.setattr(ingest, "DATA_GLOB", glob)

    rows = ingest.load_files()

    assert len(rows) == 1
    assert rows[0]["track_name"] == "Test Track"
    assert rows[0]["artist_name"] == "Test Artist"
    assert rows[0]["ms_played"] == 180000


def test_filters_null_track_name(tmp_path, monkeypatch):
    entries = [
        make_entry(master_metadata_track_name=None),  # podcast / video
        make_entry(),                                   # valid music entry
    ]
    glob = write_fixture(tmp_path, entries)
    monkeypatch.setattr(ingest, "DATA_GLOB", glob)

    rows = ingest.load_files()

    assert len(rows) == 1


def test_filters_zero_ms_played(tmp_path, monkeypatch):
    entries = [
        make_entry(ms_played=0),   # app open, nothing played
        make_entry(ms_played=None),
        make_entry(),              # valid
    ]
    glob = write_fixture(tmp_path, entries)
    monkeypatch.setattr(ingest, "DATA_GLOB", glob)

    rows = ingest.load_files()

    assert len(rows) == 1


def test_deduplicates_same_ts_and_uri(tmp_path, monkeypatch):
    entries = [
        make_entry(),
        make_entry(),  # identical (ts, uri) — should be dropped
    ]
    glob = write_fixture(tmp_path, entries)
    monkeypatch.setattr(ingest, "DATA_GLOB", glob)

    rows = ingest.load_files()

    assert len(rows) == 1


def test_missing_optional_fields_dont_crash(tmp_path, monkeypatch):
    minimal = {
        "ts": "2024-06-01T08:00:00Z",
        "ms_played": 90000,
        "master_metadata_track_name": "Minimal Track",
    }
    glob = write_fixture(tmp_path, [minimal])
    monkeypatch.setattr(ingest, "DATA_GLOB", glob)

    rows = ingest.load_files()

    assert len(rows) == 1
    assert rows[0]["platform"] is None
    assert rows[0]["artist_name"] is None
    assert rows[0]["skipped"] == 0


def test_booleans_converted_to_int(tmp_path, monkeypatch):
    entries = [
        make_entry(shuffle=True,  skipped=True,  ts="2024-01-01T10:00:00Z", spotify_track_uri="uri:1"),
        make_entry(shuffle=False, skipped=False, ts="2024-01-01T11:00:00Z", spotify_track_uri="uri:2"),
    ]
    glob = write_fixture(tmp_path, entries)
    monkeypatch.setattr(ingest, "DATA_GLOB", glob)

    rows = ingest.load_files()
    by_uri = {r["spotify_track_uri"]: r for r in rows}

    assert by_uri["uri:1"]["shuffle"] == 1
    assert by_uri["uri:1"]["skipped"] == 1
    assert by_uri["uri:2"]["shuffle"] == 0
    assert by_uri["uri:2"]["skipped"] == 0


def test_raises_when_no_files_found(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "DATA_GLOB", str(tmp_path / "*.json"))

    with pytest.raises(FileNotFoundError):
        ingest.load_files()
