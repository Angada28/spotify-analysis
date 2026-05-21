import glob
import os
import subprocess
import sys

from ingest import (
    DATA_GLOB,
    DB_PATH,
    SAMPLE_DATA_GLOB,
    SAMPLE_DB_PATH,
    main as run_ingest,
)

SOURCES = {
    "1": {
        "label":    "Real data",
        "glob":     DATA_GLOB,
        "db":       DB_PATH,
        "env_val":  "real",
        "missing_tip": (
            "Place your Spotify export files in data/my_spotify_data/.\n"
            "  (Spotify > Account > Privacy settings > Download your data)"
        ),
    },
    "2": {
        "label":    "Sample data",
        "glob":     SAMPLE_DATA_GLOB,
        "db":       SAMPLE_DB_PATH,
        "env_val":  "sample",
        "missing_tip": "Run: python3 scripts/generate_sample_data.py",
    },
}


def main():
    print("Spotify Analysis — choose a data source:")
    print("  [1] Real data   (data/my_spotify_data/)")
    print("  [2] Sample data (data/StreamingHistory_music_0.json)")
    choice = input("Enter 1 or 2: ").strip()

    if choice not in SOURCES:
        print("Invalid choice. Please enter 1 or 2.")
        sys.exit(1)

    source = SOURCES[choice]

    files = glob.glob(source["glob"])
    if not files:
        print(f"\n{source['label']} not found.")
        print(f"  {source['missing_tip']}")
        print("Try again once the files are in place.")
        sys.exit(1)

    if not os.path.exists(source["db"]):
        print(f"\nDatabase not found. Loading {source['label']}...")
        if choice == "1":
            run_ingest()
        else:
            run_ingest(db_path=SAMPLE_DB_PATH, data_glob=SAMPLE_DATA_GLOB)

    os.environ["SPOTIFY_DATA_SOURCE"] = source["env_val"]
    print(f"\nLaunching dashboard ({source['label']})...")
    print("Press Ctrl+C to stop.\n")
    subprocess.run(["streamlit", "run", "dashboard.py"])


if __name__ == "__main__":
    main()
