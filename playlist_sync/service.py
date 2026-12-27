"""Everything the window can ask for, plus the clock that syncs on its own."""
import re
import shutil
import threading
import time
import uuid

from . import autostart, browser, cloud, spotify, ytm
from .engine import empty_state, sync_pair
from .model import NeedLogin, SyncError
from .store import Store

RETRY = 30 * 60


class Service:
    def __init__(self, store: Store, redirect: str):
        self.store, self.redirect = store, redirect
        self.run_lock = threading.Lock()
        self.cancel = threading.Event()
        self.running: str | None = None
        self.progress: dict = {}
        self.pending: dict[str, dict] = {}
        self.yt_login = {"busy": False, "error": None}
        self.yt_cancel = threading.Event()
        self.sp_error: dict | None = None
        self.cloud_text: str | None = None
        self.closing = threading.Event()
        self.profile = store.dir / "youtube-profile"

    # accounts
    @property
    def free(self) -> bool:
        """Spotify without Premium: public playlists only, and only from Spotify to YouTube Music."""
        return bool(self.store.data["accounts"].get("spotify", {}).get("free"))

    def _pair(self, pair: dict) -> dict:
        return {**pair, "mode": "sp2yt"} if self.free else pair

    def _spotify(self):
        if self.free:
            return spotify.SpotifyPublic()
        token = self.store.secrets.get("spotify")
        if not token:
            raise NeedLogin("spotify")
        return spotify.Spotify(token, lambda t: self.store.set_secret("spotify", t))

    def _youtube(self) -> ytm.YouTubeMusic:
        headers = self.store.secrets.get("youtube")
        if not headers:
            raise NeedLogin("youtube")
        client = ytm.YouTubeMusic(headers)
        try:
            client.me()
            return client
        except NeedLogin:
            cookie = browser.renew(self.profile)
            if not cookie:
                raise
            headers = ytm.auth_headers(cookie, headers.get("x-goog-authuser", "0"))
            client = ytm.YouTubeMusic(headers)
            client.me()
            self.store.set_secret("youtube", headers)
            return client

    def _account(self, name: str, value: dict | None):
        with self.store.lock:
            if value:
                self.store.data["accounts"][name] = value
            else:
                self.store.data["accounts"].pop(name, None)
            self.store.save()

    def spotify_login(self, client_id: str, purpose: str = "app") -> str:
        client_id = (client_id or "").strip()
        if not re.fullmatch(r"[0-9a-f]{32}", client_id):
            raise SyncError("bad_client_id")
        url, state, verifier = spotify.begin_login(client_id, self.redirect)
        self.pending = {state: {"client_id": client_id, "verifier": verifier, "purpose": purpose}}
        self.sp_error = None
        return url

    def spotify_callback(self, query: dict) -> bool:
        job = self.pending.pop(query.get("state", ""), None)
        if not job:
            return False
        try:
            if "code" not in query:
                raise SyncError("login_cancelled")
            token = spotify.finish_login(job["client_id"], self.redirect, query["code"], job["verifier"])
            me = spotify.Spotify(token).me()
            if job["purpose"] == "cloud":
                if me["id"] != self.store.data["accounts"].get("spotify", {}).get("id"):
                    raise SyncError("other_account")
                pairs = [p for p in self.store.data["pairs"] if p.get("on", True)]
                self.cloud_text = cloud.pack(token, self.store.secrets["youtube"], pairs)
            else:
                self.store.set_secret("spotify", token)
                self._account("spotify", {**me, "client_id": job["client_id"], "since": time.time()})
            return True
        except SyncError as e:
            self.sp_error = {"code": e.code, **e.info}
            return False

    def spotify_free(self):
        self.pending, self.sp_error = {}, None
        self.store.set_secret("spotify", None)
        self._account("spotify", {"id": None, "name": "", "free": True})

    def cloud_free(self):
        pairs = [self._pair(p) for p in self.store.data["pairs"] if p.get("on", True)]
        self.cloud_text = cloud.pack({"free": True}, self.store.secrets["youtube"], pairs)

    def spotify_logout(self):
        self.store.set_secret("spotify", None)
        self._account("spotify", None)

    def youtube_login(self):
        if self.yt_login["busy"]:
            return
        self.yt_cancel.clear()
        self.yt_login = {"busy": True, "error": None}

        def work():
            error = None
            try:
                cookie = browser.sign_in(self.profile, self.yt_cancel.is_set)
                self._accept_youtube(ytm.auth_headers(cookie))
            except SyncError as e:
                error = {"code": e.code, **e.info}
            except Exception as e:
                error = {"code": "unexpected", "detail": type(e).__name__}
            self.yt_login = {"busy": False, "error": error}

        threading.Thread(target=work, daemon=True).start()

    def _accept_youtube(self, headers: dict):
        me = ytm.YouTubeMusic(headers).me()
        self.store.set_secret("youtube", headers)
        self._account("youtube", me)

    def youtube_paste(self, raw: str):
        self._accept_youtube(ytm.from_pasted(raw))
        self.yt_login = {"busy": False, "error": None}

    def youtube_logout(self):
        self.store.set_secret("youtube", None)
        self._account("youtube", None)
        shutil.rmtree(self.profile, ignore_errors=True)

    # playlists and pairs
    def playlists(self) -> dict:
        return {"sp": [] if self.free else self._spotify().playlists(), "yt": self._youtube().playlists()}

    def save_pair(self, body: dict):
        mode = body.get("mode")
        if mode not in ("both", "sp2yt", "yt2sp"):
            raise SyncError("bad_request")
        pairs = self.store.data["pairs"]
        old = next((p for p in pairs if p["id"] == body.get("id")), None)
        if self.free:
            mode = "sp2yt"
        if old:
            with self.store.lock:
                old.update(mode=mode, deletes=bool(body.get("deletes")), on=bool(body.get("on", True)))
                self.store.save()
            return
        sp, yt = str(body.get("sp") or ""), str(body.get("yt") or "")
        sp_name, yt_name = str(body.get("sp_name") or ""), str(body.get("yt_name") or "")
        if self.free:
            sp = spotify.playlist_id(sp)
        if not sp and not yt:
            raise SyncError("pick_playlist")
        if any((sp and p["sp"] == sp) or (yt and p["yt"] == yt) for p in pairs):
            raise SyncError("pair_exists")
        if self.free:
            sp_name = self._spotify().name(sp)     # also proves that the playlist is public
        if not sp:
            sp_name = yt_name
            sp = self._spotify().create(sp_name)
        if not yt:
            yt_name = sp_name
            yt = self._youtube().create(yt_name)
        with self.store.lock:
            pairs.append({"id": uuid.uuid4().hex[:8], "sp": sp, "yt": yt, "sp_name": sp_name, "yt_name": yt_name,
                          "mode": mode, "deletes": bool(body.get("deletes")), "on": True, "last": None})
            self.store.save()

    def delete_pair(self, pair_id: str):
        with self.store.lock:
            self.store.data["pairs"] = [p for p in self.store.data["pairs"] if p["id"] != pair_id]
            self.store.data["states"].pop(pair_id, None)
            self.store.save()

    def settings(self, body: dict):
        with self.store.lock:
            s = self.store.data["settings"]
            if "auto" in body:
                s["auto"] = bool(body["auto"])
            if body.get("hours") in (6, 12, 24):
                s["hours"] = body["hours"]
            if body.get("lang") in ("cs", "en"):
                s["lang"] = body["lang"]
            if "autostart" in body:
                try:
                    autostart.set_autostart(bool(body["autostart"]))
                except OSError as e:
                    raise SyncError("autostart_blocked") from e
                s["autostart"] = bool(body["autostart"])
            self.store.save()

    # sync
    def start(self, only: str | None = None, allow_mass=False) -> bool:
        if not self.run_lock.acquire(blocking=False):
            return False
        self.cancel.clear()
        threading.Thread(target=self._run, args=(only, allow_mass), daemon=True).start()
        return True

    def _run(self, only, allow_mass):
        data = self.store.data
        try:
            if not only:
                data["last_try"] = time.time()
            pairs = [p for p in data["pairs"] if (p["id"] == only if only else p.get("on", True))]
            if not pairs:
                return
            self.running, self.progress = pairs[0]["id"], {"step": "connecting"}
            good, sides, shared, retry = True, None, None, False
            try:
                sides = {"sp": self._spotify(), "yt": self._youtube()}
            except SyncError as e:
                shared = e
            for pair in pairs:
                self.running, self.progress = pair["id"], {"step": "connecting"}
                try:
                    if shared:
                        raise shared
                    state = data["states"].setdefault(pair["id"], empty_state())
                    done = sync_pair(self._pair(pair), state, sides, emit=self._emit, save=self.store.save,
                                     stopped=self.cancel.is_set, allow_mass=allow_mass)
                    pair["last"] = {"at": time.time(), "done": done}
                except SyncError as e:
                    good = False
                    retry |= e.code in ("offline", "service", "rate_limited")
                    pair["last"] = {"at": time.time(), "error": {"code": e.code, **e.info}}
                    if e.code in ("need_login", "rate_limited", "offline", "stopped"):
                        shared = e            # the other pairs would end the same way
                except Exception as e:        # a bug in one pair must not stop the clock
                    good = False
                    pair["last"] = {"at": time.time(), "error": {"code": "unexpected", "detail": type(e).__name__}}
                self.store.save()
            if not only:
                data["retry"] = retry         # an outage is tried again soon, a missing login is not
                if good:
                    data["last_ok"] = time.time()
            self.store.save()
        finally:
            self.running, self.progress = None, {}
            self.run_lock.release()

    def _emit(self, step, **info):
        self.progress = {"step": step, **info}

    def next_run(self) -> float | None:
        d = self.store.data
        if not d["settings"]["auto"] or not any(p.get("on", True) for p in d["pairs"]):
            return None
        period = d["settings"]["hours"] * 3600
        if not d["last_try"]:
            return time.time()
        return d["last_try"] + (RETRY if d.get("retry") else period)

    def clock(self):
        while not self.closing.wait(30):
            due = self.next_run()
            if due is not None and time.time() >= due:
                self.start()

    def view(self) -> dict:
        d = self.store.data
        failed = {pid: sorted(({"title": f["title"], "artist": f["artist"], "side": key[:2]}
                               for key, f in s.get("failed", {}).items()), key=lambda f: f["title"].casefold())
                  for pid, s in d["states"].items()}
        linked = {pid: len(s.get("links", [])) for pid, s in d["states"].items()}
        return {"settings": d["settings"], "accounts": d["accounts"], "last_ok": d["last_ok"],
                "pairs": [{**self._pair(p), "failed": failed.get(p["id"], []), "linked": linked.get(p["id"], 0)}
                          for p in d["pairs"]],
                "running": self.running, "progress": self.progress, "next": self.next_run(),
                "yt_login": self.yt_login, "sp_error": self.sp_error, "cloud": self.cloud_text is not None,
                "redirect": self.redirect, "free": self.free, "damaged": self.store.damaged}
