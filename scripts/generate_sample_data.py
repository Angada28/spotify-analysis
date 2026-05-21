import json
import random
from datetime import datetime, timedelta

random.seed(42)

LIBRARY = [
    ("Drake", "Certified Lover Boy", ["Champagne Poetry", "TSU", "Way 2 Sexy", "Girls Want Girls", "Love All"]),
    ("Drake", "Scorpion", ["God's Plan", "In My Feelings", "Nice For What", "Mob Ties", "After Dark"]),
    ("Kendrick Lamar", "Mr. Morale & The Big Steppers", ["Die Hard", "N95", "Silent Hill", "Count Me Out", "Purple Hearts"]),
    ("Kendrick Lamar", "DAMN.", ["HUMBLE.", "DNA.", "LOVE.", "LOYALTY.", "ELEMENT."]),
    ("The Weeknd", "After Hours", ["Blinding Lights", "Save Your Tears", "Heartless", "In Your Eyes", "Too Late"]),
    ("The Weeknd", "Dawn FM", ["Sacrifice", "Out of Time", "Here We Go... Again", "Best Friends", "I Heard You're Married"]),
    ("Tyler, the Creator", "IGOR", ["EARFQUAKE", "I THINK", "RUNNING OUT OF TIME", "NEW MAGIC WAND", "A BOY IS A GUN*"]),
    ("Tyler, the Creator", "Call Me If You Get Lost", ["LUMBERJACK", "WUSYANAME", "MASSA", "JUGGERNAUT", "MANIFESTO"]),
    ("Frank Ocean", "Blonde", ["Nikes", "Ivy", "Pink + White", "Solo", "Self Control"]),
    ("J. Cole", "2014 Forest Hills Drive", ["Apparently", "No Role Modelz", "Love Yourz", "G.O.M.D.", "A Tale of 2 Citiez"]),
    ("SZA", "SOS", ["Kill Bill", "Seek & Destroy", "Low", "Gone Girl", "Conceited"]),
    ("Baby Keem", "The Melodic Blue", ["family ties", "issues", "trademark da dopeboy", "lost souls", "first order of business"]),
    ("Playboi Carti", "Whole Lotta Red", ["Rockstar Made", "New Tank", "Sky", "ILoveUIHateU", "Meh"]),
    ("Travis Scott", "ASTROWORLD", ["SICKO MODE", "STARGAZING", "CAROUSEL", "COFFEE BEAN", "WAKE UP"]),
    ("Metro Boomin", "Heroes & Villains", ["Superhero", "On Time", "Around Me", "Trance", "Too Many Nights"]),
]

PLATFORMS = ["Android", "iOS", "Windows", "Cast to device", "Web Player"]
REASONS = ["trackdone", "fwdbtn", "backbtn", "clickrow", "playbtn"]
COUNTRIES = ["CA", "CA", "CA", "US", "US"]


def random_ms(skipped: bool) -> int:
    if skipped:
        return random.randint(5000, 25000)
    return random.randint(120000, 280000)


def generate_streaming_history(num_entries: int = 800):
    entries = []
    ts = datetime(2024, 1, 1, 8, 0, 0)

    for _ in range(num_entries):
        artist, album, tracks = random.choice(LIBRARY)
        track = random.choice(tracks)
        skipped = random.random() < 0.15
        ms = random_ms(skipped)
        platform = random.choices(PLATFORMS, weights=[30, 25, 20, 10, 15])[0]

        entries.append({
            "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "username": "angad28",
            "platform": platform,
            "ms_played": ms,
            "conn_country": random.choice(COUNTRIES),
            "ip_addr_decrypted": None,
            "master_metadata_track_name": track,
            "master_metadata_album_artist_name": artist,
            "master_metadata_album_album_name": album,
            "spotify_track_uri": f"spotify:track:{random.randint(10**21, 10**22 - 1):022x}",
            "episode_name": None,
            "episode_show_name": None,
            "spotify_episode_uri": None,
            "reason_start": random.choice(REASONS),
            "reason_end": "trackdone" if not skipped else "fwdbtn",
            "shuffle": random.random() < 0.4,
            "skipped": skipped,
            "offline": random.random() < 0.05,
            "offline_timestamp": None,
            "incognito_mode": False,
        })

        gap_minutes = random.choices(
            [3, 10, 60, 480],
            weights=[50, 25, 15, 10]
        )[0]
        ts += timedelta(minutes=gap_minutes + ms // 60000)

    return entries


def generate_playlists():
    playlists = []
    playlist_defs = [
        ("Rap Rotation", ["God's Plan", "HUMBLE.", "Blinding Lights", "EARFQUAKE", "Nikes", "Kill Bill", "family ties"]),
        ("Chill Vibes", ["Pink + White", "Solo", "Self Control", "Love Yourz", "Apparently", "Save Your Tears"]),
        ("Hype Hits", ["SICKO MODE", "DNA.", "LUMBERJACK", "Rockstar Made", "Superhero", "STARGAZING"]),
    ]

    track_lookup = {}
    for artist, album, tracks in LIBRARY:
        for t in tracks:
            track_lookup[t] = (artist, album)

    for name, track_names in playlist_defs:
        items = []
        for t in track_names:
            if t in track_lookup:
                artist, album = track_lookup[t]
                items.append({
                    "track": {
                        "trackName": t,
                        "artistName": artist,
                        "albumName": album,
                        "trackUri": f"spotify:track:{random.randint(10**21, 10**22 - 1):022x}",
                    },
                    "addedDate": "2024-01-15",
                })
        playlists.append({"name": name, "lastModifiedDate": "2024-03-01", "items": items, "numberOfFollowers": 0})

    return {"playlists": playlists}


if __name__ == "__main__":
    import os
    os.makedirs("data", exist_ok=True)

    history = generate_streaming_history(800)
    with open("data/StreamingHistory_music_0.json", "w") as f:
        json.dump(history, f, indent=2)

    playlists = generate_playlists()
    with open("data/Playlist1.json", "w") as f:
        json.dump(playlists, f, indent=2)

    print(f"Generated {len(history)} streaming history entries")
    print(f"Generated {len(playlists['playlists'])} playlists")
    print("Files written to data/")
