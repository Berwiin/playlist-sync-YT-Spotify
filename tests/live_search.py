"""Asks the real YouTube Music, without any account. Run by hand or in CI."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from playlist_sync.model import Track
from playlist_sync.spotify import SpotifyPublic
from playlist_sync.ytm import YouTubeMusic

WANTED = [("Bohemian Rhapsody - Remastered 2011", ["Queen"], 354), ("One Dance", ["Drake", "Wizkid", "Kyla"], 173),
          ("Blinding Lights", ["The Weeknd"], 200), ("Around the World", ["Daft Punk"], 429),
          ("Lose Yourself", ["Eminem"], 326), ("Jožin z bažin", ["Ivan Mládek"], 0),
          ("Creep", ["Radiohead"], 238), ("Malotraktorem", ["Mig 21"], 0), ("Nonexistent Qwxz Song 91", ["Nobody Qwxz"], 100)]
yt, hits = YouTubeMusic(None), 0
for title, artists, seconds in WANTED:
    found = yt.find(Track("x", title, artists, seconds or None))
    hits += bool(found)
    print(f"{title} | {artists[0]}  ->  {found and (found.title, found.artist, found.duration)}")
rows = yt._do(lambda y: y.search("top hits", filter="community_playlists", limit=5))
listing = yt.read(rows[0]["browseId"])
print("public playlist:", len(listing), "tracks, playable", sum(bool(t.id) for t in listing))
top = SpotifyPublic().read("37i9dQZF1DXcBWIGoYBM5M")
print("Spotify without Premium:", len(top), "tracks, first", top[0].artists, top[0].title, top[0].duration)
sys.exit(0 if hits >= 6 and listing and top else 1)
