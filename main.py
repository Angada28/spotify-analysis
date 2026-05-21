import argparse

from ingest import SAMPLE_DATA_GLOB, SAMPLE_DB_PATH, main as run_ingest
from quality import main as run_quality


def main():
    parser = argparse.ArgumentParser(description="Spotify analysis pipeline")
    parser.add_argument(
        "step",
        nargs="?",
        choices=["ingest", "quality"],
        help="Pipeline step to run. Omit to run ingest.",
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
    elif args.step == "quality":
        run_quality()
    else:
        if args.sample:
            run_ingest(db_path=SAMPLE_DB_PATH, data_glob=SAMPLE_DATA_GLOB)
        else:
            run_ingest()


if __name__ == "__main__":
    main()
