"""
data/sample/generate_sample_data.py
────────────────────────────────────
Generates realistic Apple Music royalty sample data
for local testing — no Snowflake needed.

Creates:
  - royalty_transactions.csv  (50,000 rows)
  - artists.csv               (500 rows)
  - tracks.csv                (2,000 rows)

Run:
    python data/sample/generate_sample_data.py
"""

import random
import csv
from pathlib import Path
from datetime import date, timedelta

random.seed(42)

OUT = Path(__file__).parent
OUT.mkdir(parents=True, exist_ok=True)

# ── Reference data ────────────────────────────────────────────
GENRES      = ["Pop", "Hip-Hop", "R&B", "Rock", "Electronic", "Latin",
               "Country", "Jazz", "Classical", "K-Pop"]
TERRITORIES = ["United States", "United Kingdom", "Germany", "Japan",
               "Brazil", "Canada", "Australia", "France", "South Korea", "Mexico"]
STREAM_TYPES = ["PAID", "FREE", "RADIO"]
DEVICES      = ["iPhone", "iPad", "Mac", "HomePod", "Apple Watch", "AppleTV"]
LABEL_TYPES  = ["MAJOR", "INDIE", "INDEPENDENT"]
FIRST        = ["Taylor", "Drake", "Billie", "Kendrick", "Ariana", "The", "Ed",
                "Olivia", "Harry", "Doja", "Post", "Bad", "Dua", "Justin"]
LAST         = ["Swift", "Lamar", "Eilish", "Sheeran", "Styles", "Rodrigo",
                "Malone", "Cat", "Bunny", "Lipa", "Bieber", "Grande", "Weeknd"]

# ── Artists ───────────────────────────────────────────────────
artists = []
for i in range(1, 501):
    artists.append({
        "ARTIST_ID":        f"ART{i:04d}",
        "ARTIST_NAME":      f"{random.choice(FIRST)} {random.choice(LAST)} {i}",
        "PRIMARY_GENRE":    random.choice(GENRES),
        "COUNTRY_OF_ORIGIN":random.choice(TERRITORIES),
        "DEBUT_DATE":       (date(2005,1,1) + timedelta(days=random.randint(0,5000))).isoformat(),
        "LABEL_TYPE":       random.choice(LABEL_TYPES),
    })

with open(OUT / "artists.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=artists[0].keys())
    w.writeheader(); w.writerows(artists)
print(f"✅ artists.csv — {len(artists)} rows")

# ── Tracks ────────────────────────────────────────────────────
tracks = []
adj  = ["Golden", "Midnight", "Electric", "Broken", "Neon", "Silver", "Wild", "Lost"]
noun = ["Dreams", "Hearts", "Nights", "Waves", "Fire", "Rain", "Light", "Skies"]

for i in range(1, 2001):
    artist = random.choice(artists)
    tracks.append({
        "TRACK_ID":       f"TRK{i:05d}",
        "ARTIST_ID":      artist["ARTIST_ID"],
        "TRACK_TITLE":    f"{random.choice(adj)} {random.choice(noun)} {i}",
        "ALBUM_TITLE":    f"{random.choice(adj)} Album Vol.{random.randint(1,5)}",
        "RELEASE_DATE":   (date(2018,1,1) + timedelta(days=random.randint(0,2000))).isoformat(),
        "DURATION_SECONDS": random.randint(120, 360),
        "GENRE":          artist["PRIMARY_GENRE"],
        "EXPLICIT_FLAG":  random.choice(["Y", "N"]),
    })

with open(OUT / "tracks.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=tracks[0].keys())
    w.writeheader(); w.writerows(tracks)
print(f"✅ tracks.csv — {len(tracks)} rows")

# ── Royalty Transactions ──────────────────────────────────────
transactions = []
start = date(2022, 1, 1)

for i in range(1, 50001):
    track   = random.choice(tracks)
    artist  = next(a for a in artists if a["ARTIST_ID"] == track["ARTIST_ID"])
    txn_date = start + timedelta(days=random.randint(0, 730))
    streams  = random.randint(100, 500000)
    royalty_rate   = round(random.uniform(0.003, 0.008), 6)
    gross_revenue  = round(streams * random.uniform(0.004, 0.012), 6)
    net_revenue    = round(gross_revenue * random.uniform(0.7, 0.9), 6)
    royalty_amount = round(gross_revenue * royalty_rate, 6)

    transactions.append({
        "TRANSACTION_ID":   f"TXN{i:07d}",
        "TRACK_ID":         track["TRACK_ID"],
        "ARTIST_ID":        artist["ARTIST_ID"],
        "LABEL_ID":         f"LBL{random.randint(1,50):03d}",
        "TRANSACTION_DATE": txn_date.isoformat(),
        "GROSS_REVENUE":    gross_revenue,
        "NET_REVENUE":      net_revenue,
        "ROYALTY_RATE":     royalty_rate,
        "ROYALTY_AMOUNT":   royalty_amount,
        "TERRITORY":        random.choice(TERRITORIES),
        "STREAM_TYPE":      random.choice(STREAM_TYPES),
        "DEVICE_TYPE":      random.choice(DEVICES),
        "GENRE":            track["GENRE"],
        "STREAM_COUNT":     streams,
        "DOWNLOAD_COUNT":   random.randint(0, int(streams * 0.05)),
    })

with open(OUT / "royalty_transactions.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=transactions[0].keys())
    w.writeheader(); w.writerows(transactions)
print(f"✅ royalty_transactions.csv — {len(transactions)} rows")
print(f"\nAll sample data written to: {OUT}")
