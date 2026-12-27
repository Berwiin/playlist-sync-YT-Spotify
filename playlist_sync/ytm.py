"""YouTube Music through the unofficial library ytmusicapi."""
import time

import requests
from ytmusicapi import YTMusic
from ytmusicapi.exceptions import YTMusicError, YTMusicServerError, YTMusicUserError

from .matching import best_match, search_text
from .model import NeedLogin, RateLimited, SyncError, Track

AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0"


def auth_headers(cookie: str, authuser: str = "0") -> dict:
    return {"user-agent": AGENT, "accept": "*/*", "accept-language": "en-US,en;q=0.5",
            "content-type": "application/json", "origin": "https://music.youtube.com",
            "x-goog-authuser": authuser, "cookie": cookie,
            "authorization": "SAPISIDHASH placeholder"}     # the library computes the real value


def from_pasted(raw: str) -> dict:
    """Request headers copied from the browser, in either "name: value" or two line form."""
    lines = [l.strip() for l in raw.replace("\r", "").split("\n") if l.strip()]
    found = {}
    for i, line in enumerate(lines):
        for name in ("cookie", "x-goog-authuser"):
            if line.lower().startswith(name + ":"):
                value = line[len(name) + 1:].strip()
                found[name] = value or (lines[i + 1] if i + 1 < len(lines) else "")
            elif line.lower() == name and i + 1 < len(lines):
                found[name] = lines[i + 1]
    if "__Secure-3PAPISID" not in found.get("cookie", ""):
        raise SyncError("bad_headers")
    return auth_headers(found["cookie"], found.get("x-goog-authuser", "0"))


class YouTubeMusic:
    def __init__(self, headers: dict | None):
        self.headers = headers
        self._client = None

    def _do(self, action, retry=True):
        for attempt in range(4 if retry else 1):
            try:
                if self._client is None:
                    self._client = YTMusic(dict(self.headers) if self.headers else None)
                return action(self._client)
            except YTMusicServerError as e:
                text = str(e)
                if "HTTP 401" in text or "HTTP 403" in text:
                    raise NeedLogin("youtube") from e
                if "HTTP 404" in text:
                    raise SyncError("playlist_gone", service="youtube") from e
                if "HTTP 429" in text:
                    if attempt == 3 or not retry:
                        raise RateLimited("youtube", 600) from e
                    time.sleep(15 * (attempt + 1))
                elif attempt == 3 or not retry:
                    raise SyncError("service", service="youtube", status=text[:120]) from e
                else:
                    time.sleep(2 ** attempt)
            except YTMusicUserError as e:
                raise NeedLogin("youtube") from e
            except (requests.RequestException, ConnectionError) as e:
                if attempt == 3 or not retry:
                    raise SyncError("offline", service="youtube") from e
                time.sleep(2 ** attempt)
            except (YTMusicError, KeyError, IndexError, TypeError) as e:
                # The page looks different than the library expects. Signed out sessions end up here too.
                raise SyncError("youtube_changed", detail=type(e).__name__) from e

    def me(self) -> dict:
        try:
            data = self._do(lambda y: y.get_account_info())
        except SyncError as e:
            if e.code == "youtube_changed":        # no account in the menu means nobody is signed in
                raise NeedLogin("youtube") from e
            raise
        return {"id": data.get("channelHandle") or data["accountName"], "name": data["accountName"]}

    def playlists(self) -> list[dict]:
        rows = self._do(lambda y: y.get_library_playlists(limit=None))
        return [{"id": r["playlistId"], "name": r["title"], "count": _number(r.get("count"))}
                for r in rows if r.get("playlistId") not in (None, "LM", "SE")
                and not r["playlistId"].startswith("RD")]

    def create(self, name: str) -> str:
        made = self._do(lambda y: y.create_playlist(name, ""), retry=False)
        if not isinstance(made, str):
            raise SyncError("service", service="youtube", status="create")
        return made

    def read(self, playlist: str) -> list[Track]:
        data = self._do(lambda y: y.get_playlist(playlist, limit=None))
        out = []
        for row in data["tracks"]:
            playable = row.get("videoId") if row.get("isAvailable", True) else None
            out.append(self._track(row, playable))
        return out

    @staticmethod
    def _track(row: dict, video: str | None) -> Track:
        return Track(video, row.get("title") or "", [a["name"] for a in row.get("artists") or [] if a.get("name")],
                     row.get("duration_seconds"), {"videoId": row.get("videoId"), "setVideoId": row.get("setVideoId")})

    def find(self, track: Track) -> Track | None:
        title, artist = search_text(track)
        everyone = ", ".join(track.artists[:3])
        # Album recordings first. Videos only when there is none, because many are copies by strangers.
        attempts = [(f"{artist} {title}", "songs"), (f"{title} {everyone}", "songs"), (f"{artist} {title}", "videos")]
        for query, kind in attempts:
            rows = self._do(lambda y: y.search(query.strip(), filter=kind, limit=20))
            hit = best_match(track, [self._track(r, r.get("videoId")) for r in rows[:20]])
            if hit:
                return hit
        return None

    def add(self, playlist: str, ids: list[str]):
        # duplicates=True only turns off YouTube's own check, which would refuse the whole batch.
        answer = self._do(lambda y: y.add_playlist_items(playlist, ids, duplicates=True), retry=False)
        if "SUCCEEDED" not in str(answer.get("status") if isinstance(answer, dict) else answer):
            raise SyncError("service", service="youtube", status="add")

    def remove(self, playlist: str, tracks: list[Track]):
        rows = [t.extra for t in tracks if t.extra.get("setVideoId")]
        if not rows:
            raise SyncError("not_owner", service="youtube")
        for i in range(0, len(rows), 50):
            answer = self._do(lambda y: y.remove_playlist_items(playlist, rows[i:i + 50]), retry=False)
            if "SUCCEEDED" not in str(answer):
                raise SyncError("service", service="youtube", status="remove")


def _number(value) -> int | None:
    digits = "".join(c for c in str(value or "") if c.isdigit())
    return int(digits) if digits else None
