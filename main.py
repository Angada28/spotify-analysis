import argparse

from ingest import SAMPLE_DATA_GLOB, SAMPLE_DB_PATH, main as run_ingest
from quality import main as run_quality
from visualize import (
    hourly_listening,
    most_skipped,
    platform_hours,
    skip_rate_by_artist,
    top_albums_per_artist,
    top_artists,
)


def run_visualize():
    top_artists()
    most_skipped()
    hourly_listening()
    skip_rate_by_artist()
    platform_hours()
    top_albums_per_artist()


def main():
    parser = argparse.ArgumentParser(description="Spotify analysis pipeline")
    parser.add_argument(
        "step",
        nargs="?",
        choices=["ingest", "visualize", "quality"],
        help="Pipeline step to run. Omit to run ingest + visualize in sequence.",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Use sample data (data/StreamingHistory_music_0.json → db/spotify-sample.db).",
    )
    args = parser.parse_args()

    if args.step == "ingest":
        if args.sample:
            run_ingest(db_path=SAMPLE_DB_PATH, data_glob=SAMPLE_DATA_GLOB)
        else:
            run_ingest()
    elif args.step == "visualize":
        run_visualize()
    elif args.step == "quality":
        run_quality()
    else:
        run_ingest()
        run_visualize()


if __name__ == "__main__":
    main()
