"""Small Spotify Web API client. Uses PKCE, so there is no client secret anywhere."""
import base64
import hashlib
import secrets
import threading
import time
from urllib.parse import urlencode

import requests

from .matching import best_match, search_text
from .model import NeedLogin, RateLimited, SyncError, Track

API = "https://api.spotify.com/v1"
ACCOUNTS = "https://accounts.spotify.com"
SCOPES = "playlist-read-private playlist-read-collaborative playlist-modify-private playlist-modify-public"


def begin_login(client_id: str, redirect: str) -> tuple[str, str, str]:
    """Returns (address to open, state, verifier)."""
    verifier, state = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    query = urlencode({"client_id": client_id, "response_type": "code", "redirect_uri": redirect, "state": state,
                       "scope": SCOPES, "code_challenge_method": "S256", "code_challenge": challenge,
                       "show_dialog": "true"})
    return f"{ACCOUNTS}/authorize?{query}", state, verifier


def finish_login(client_id: str, redirect: str, code: str, verifier: str) -> dict:
    return _token({"grant_type": "authorization_code", "code": code, "redirect_uri": redirect,
                   "client_id": client_id, "code_verifier": verifier}, client_id, None)


def _token(form: dict, client_id: str, old_refresh: str | None) -> dict:
    try:
        r = requests.post(f"{ACCOUNTS}/api/token", data=form, timeout=30)
    except requests.RequestException as e:
        raise SyncError("offline", service="spotify") from e
    if r.status_code in (400, 401):
        raise NeedLogin("spotify")
    if not r.ok:
        raise SyncError("service", service="spotify", status=r.status_code)
    data = r.json()
    return {"client_id": client_id, "access": data["access_token"], "until": time.time() + data["expires_in"] - 60,
            "refresh": data.get("refresh_token") or old_refresh}


class Spotify:
    def __init__(self, token: dict, on_token=lambda token: None):
        self.token, self.on_token = dict(token), on_token
        self._lock = threading.Lock()

    def _access(self, force=False) -> str:
        with self._lock:
            if force or self.token.get("until", 0) < time.time():
                fresh = _token({"grant_type": "refresh_token", "refresh_token": self.token["refresh"],
                                "client_id": self.token["client_id"]}, self.token["client_id"], self.token["refresh"])
                self.token.update(fresh)
                self.on_token(dict(self.token))    # the refresh token rotates, so it must be stored at once
            return self.token["access"]

    def _call(self, method: str, path: str, **kw):
        renewed = False
        for attempt in range(6):
            try:
                r = requests.request(method, API + path, timeout=30, **kw,
                                     headers={"Authorization": "Bearer " + self._access(force=renewed is None)})
            except requests.RequestException as e:
                # Only reading is repeated. A repeated POST could add a track twice.
                if method == "GET" and attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                raise SyncError("offline", service="spotify") from e
            if r.status_code == 401 and renewed is False:
                renewed = None                     # ask for a new token exactly once
                continue
            if renewed is None:
                renewed = True
            if r.status_code == 401:
                raise NeedLogin("spotify")
            if r.status_code == 429:
                wait = int(r.headers.get("Retry-After") or 5)
                if wait > 60 or "QUOTA" in r.text.upper():
                    raise RateLimited("spotify", wait)
                time.sleep(wait + 1)
                continue
            if r.status_code >= 500 and method == "GET" and attempt < 4:
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 403:
                raise SyncError("spotify_403")
            if r.status_code == 404:
                raise SyncError("playlist_gone", service="spotify")
            if not r.ok:
                raise SyncError("service", service="spotify", status=r.status_code)
            return r.json() if r.content else {}
        raise RateLimited("spotify", 60)

    def me(self) -> dict:
        data = self._call("GET", "/me")
        return {"id": data["id"], "name": data.get("display_name") or data["id"]}

    def playlists(self) -> list[dict]:
        me, out, offset = self.me()["id"], [], 0
        while True:
            page = self._call("GET", "/me/playlists", params={"limit": 50, "offset": offset})
            for p in page["items"]:
                if p and (p["owner"]["id"] == me or p.get("collaborative")):
                    info = p.get("items") or p.get("tracks") or {}
                    out.append({"id": p["id"], "name": p["name"], "count": info.get("total")})
            offset += 50
            if not page.get("next"):
                return out

    def create(self, name: str) -> str:
        return self._call("POST", "/me/playlists", json={"name": name, "public": False})["id"]

    def read(self, playlist: str) -> list[Track]:
        out, offset = [], 0
        while True:
            page = self._call("GET", f"/playlists/{playlist}/items", params={"limit": 50, "offset": offset})
            for row in page["items"]:
                item = row.get("item") or row.get("track")
                if item and item.get("type", "track") == "track" and not row.get("is_local"):
                    out.append(self._track(item))
            offset += 50
            if not page.get("next"):
                return out

    @staticmethod
    def _track(item: dict) -> Track:
        return Track(item.get("id"), item.get("name") or "", [a["name"] for a in item.get("artists", []) if a.get("name")],
                     round((item.get("duration_ms") or 0) / 1000) or None)

    def find(self, track: Track) -> Track | None:
        title, artist = search_text(track)
        queries = [f'track:"{title}" artist:"{artist}"', f"{title} {artist}"]
        if " - " in title:
            queries.append(title)                  # a video named "Artist - Title" on someone's channel
        for query in queries:
            page = self._call("GET", "/search", params={"q": query[:240], "type": "track", "limit": 10})
            hit = best_match(track, [self._track(t) for t in page["tracks"]["items"] if t])
            if hit:
                return hit
        return None

    def add(self, playlist: str, ids: list[str]):
        for i in range(0, len(ids), 50):
            self._call("POST", f"/playlists/{playlist}/items",
                       json={"uris": [f"spotify:track:{x}" for x in ids[i:i + 50]]})

    def remove(self, playlist: str, tracks: list[Track]):
        ids = list(dict.fromkeys(t.id for t in tracks))
        for i in range(0, len(ids), 50):
            self._call("DELETE", f"/playlists/{playlist}/items",
                       json={"items": [{"uri": f"spotify:track:{x}"} for x in ids[i:i + 50]]})
