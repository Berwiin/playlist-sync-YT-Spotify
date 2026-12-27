"""The window is a local web page. The server listens only on this computer."""
import hmac
import json
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from . import __version__
from .model import SyncError
from .service import Service

PORT = 43117
WEB = Path(getattr(sys, "_MEIPASS", Path(__file__).parent.parent)) / "playlist_sync" / "web"


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"     # on Windows this would allow two copies at once

    def __init__(self, store, port=PORT):
        super().__init__(("127.0.0.1", port), Handler)
        self.port = self.server_address[1]
        self.token = secrets.token_urlsafe(24)
        self.service = Service(store, f"http://127.0.0.1:{self.port}/callback")
        self.seen = time.time()

    @property
    def address(self):
        return f"http://127.0.0.1:{self.port}/#{self.token}"


class Handler(BaseHTTPRequestHandler):
    server: Server
    timeout = 30

    def log_message(self, *args):
        pass

    def _send(self, status, body, kind="application/json; charset=utf-8"):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                         "script-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def _trusted(self) -> bool:
        # The host check stops other websites from reaching this server through DNS tricks.
        return self.headers.get("Host") == f"127.0.0.1:{self.server.port}"

    def _token_ok(self) -> bool:
        return hmac.compare_digest(self.headers.get("X-Token", "").encode(), self.server.token.encode())

    def do_GET(self):
        url, service = urlsplit(self.path), self.server.service
        if not self._trusted():
            return self._send(403, {"error": {"code": "bad_request"}})
        if url.path == "/":
            return self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/app.js":
            return self._send(200, (WEB / "app.js").read_bytes(), "text/javascript; charset=utf-8")
        if url.path == "/callback":
            ok = service.spotify_callback(dict(parse_qsl(url.query)))
            return self._send(200, (WEB / ("done.html" if ok else "failed.html")).read_bytes(), "text/html; charset=utf-8")
        if not self._token_ok():
            return self._send(403, {"error": {"code": "bad_request"}})
        self.server.seen = time.time()
        if url.path == "/api/state":
            return self._send(200, {**service.view(), "version": __version__})
        if url.path == "/api/playlists":
            return self._answer(service.playlists)
        self._send(404, {"error": {"code": "bad_request"}})

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not self._trusted() or not self._token_ok() or size > 200_000:
            return self._send(403, {"error": {"code": "bad_request"}})
        self.server.seen = time.time()
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
            assert isinstance(body, dict)
        except (ValueError, AssertionError):
            return self._send(400, {"error": {"code": "bad_request"}})
        s = self.server.service

        def login(purpose):
            webbrowser.open(s.spotify_login(body.get("client_id"), purpose))

        def cloud_login():
            if not s.store.secrets.get("youtube") or not s.store.data["pairs"]:
                raise SyncError("bad_request")
            if s.free:
                return s.cloud_free()
            body["client_id"] = s.store.data["accounts"]["spotify"]["client_id"]
            login("cloud")

        def cloud_text():
            text, s.cloud_text = s.cloud_text, None       # shown once and then forgotten
            return {"text": text}

        def leave():
            s.cancel.set()
            s.yt_cancel.set()
            threading.Thread(target=self.server.stop_soon, daemon=True).start()

        actions = {
            "/api/settings": lambda: s.settings(body),
            "/api/spotify/login": lambda: login("app"),
            "/api/spotify/free": s.spotify_free,
            "/api/spotify/logout": s.spotify_logout,
            "/api/youtube/login": s.youtube_login,
            "/api/youtube/cancel": s.yt_cancel.set,
            "/api/youtube/paste": lambda: s.youtube_paste(str(body.get("text") or "")),
            "/api/youtube/logout": s.youtube_logout,
            "/api/pairs/save": lambda: s.save_pair(body),
            "/api/pairs/delete": lambda: s.delete_pair(str(body.get("id"))),
            "/api/sync": lambda: {"started": s.start(body.get("pair"), body.get("allow") is True)},
            "/api/stop": s.cancel.set,
            "/api/cloud/login": cloud_login,
            "/api/cloud/text": cloud_text,
            "/api/quit": leave,
        }
        action = actions.get(self.path)
        if not action:
            return self._send(404, {"error": {"code": "bad_request"}})
        self._answer(action)

    def _answer(self, action):
        try:
            self._send(200, action() or {})
        except SyncError as e:
            self._send(200, {"error": {"code": e.code, **e.info}})
        except (BrokenPipeError, ConnectionError):
            pass
        except Exception as e:
            self._send(200, {"error": {"code": "unexpected", "detail": type(e).__name__}})


def _stop_soon(self: Server):
    time.sleep(0.4)
    self.service.closing.set()
    self.service.run_lock.acquire(timeout=20)       # let a running batch finish and save
    self.shutdown()


Server.stop_soon = _stop_soon
