"""Runs without a window in GitHub Actions. Prints only counts, never names of songs or playlists."""
import base64
import json
import os
import sys
import time
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from .engine import empty_state, sync_pair
from .model import SyncError
from .spotify import Spotify, SpotifyPublic
from .ytm import YouTubeMusic


def pack(spotify: dict, youtube: dict, pairs: list) -> str:
    """The one text the user stores as the GitHub secret SYNC_CONFIG."""
    small = [{k: p[k] for k in ("id", "sp", "yt", "mode", "deletes")} for p in pairs]
    value = {"key": Fernet.generate_key().decode(), "spotify": spotify, "youtube": youtube, "pairs": small}
    return base64.b64encode(json.dumps(value, separators=(",", ":")).encode()).decode()


def main(state_file: str) -> int:
    secret = os.environ.get("SYNC_CONFIG", "").strip()
    try:
        config = json.loads(base64.b64decode(secret, validate=True))
        lock = Fernet(config["key"])
    except (ValueError, KeyError):
        print("::error::The secret SYNC_CONFIG is missing or damaged. Create it again in the app.")
        return 1
    path, memory = Path(state_file), {"states": {}}
    if path.exists():
        try:
            memory = json.loads(lock.decrypt(path.read_bytes()))
        except InvalidToken:
            print("The saved memory belongs to an older secret, starting a new one.")

    def save():
        memory["saved"] = int(time.time())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(lock.encrypt(json.dumps(memory).encode()))

    def on_token(token):                     # Spotify replaces the refresh token on every use
        memory["spotify"] = token
        save()

    if config["spotify"].get("free"):
        spotify = SpotifyPublic()
    else:
        spotify = Spotify(memory.get("spotify") or config["spotify"], on_token)
    sides = {"sp": spotify, "yt": YouTubeMusic(config["youtube"])}
    bad = 0
    for number, pair in enumerate(config["pairs"], 1):
        state = memory["states"].setdefault(pair["id"], empty_state())
        try:
            done = sync_pair(pair, state, sides, save=save)
            print(f"Pair {number}: " + ", ".join(f"{k} {v}" for k, v in done.items()))
        except SyncError as e:
            bad += e.code != "rate_limited"
            level = "warning" if e.code == "rate_limited" else "error"
            print(f"::{level}::Pair {number}: {e.code} {json.dumps(e.info)}")
            if e.code in ("need_login", "rate_limited"):
                break
        finally:
            save()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
