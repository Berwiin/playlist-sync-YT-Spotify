"""Google sign in through a browser that is already on the computer.

A separate, empty browser profile is opened. The user signs in there and the program reads only the
YouTube cookies of that profile. The user's normal browser and its data are never touched.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import websocket

from .model import SyncError

HOME = "https://music.youtube.com/"
SIGN_IN = ("https://accounts.google.com/ServiceLogin?service=youtube&continue="
           "https%3A%2F%2Fwww.youtube.com%2Fsignin%3Faction_handle_signin%3Dtrue%26next%3D"
           "https%253A%252F%252Fmusic.youtube.com%252F")
WANTED = {"SID", "HSID", "SSID", "APISID", "SAPISID", "LOGIN_INFO", "SIDCC", "VISITOR_INFO1_LIVE", "YSC", "SOCS"}


def find_browser() -> str | None:
    if custom := os.environ.get("PLAYLISTSYNC_BROWSER"):
        return custom
    if sys.platform == "win32":
        roots = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        names = [r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe",
                 r"BraveSoftware\Brave-Browser\Application\brave.exe"]
        options = [os.path.join(r, n) for n in names for r in roots if r]
    elif sys.platform == "darwin":
        names = ["Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"]
        options = [f"{r}/{n}.app/Contents/MacOS/{n}" for n in names
                   for r in ("/Applications", str(Path.home() / "Applications"))]
    else:
        options = [shutil.which(n) or "" for n in
                   ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser")]
    return next((o for o in options if o and os.path.isfile(o)), None)


def open_app_window(url: str, profile: Path):
    """The interface in a window of its own, without tabs and an address bar."""
    browser = find_browser()
    if browser:
        try:
            subprocess.Popen([browser, f"--app={url}", f"--user-data-dir={profile}", "--window-size=1080,820",
                              "--no-first-run", "--no-default-browser-check"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    webbrowser.open(url)


class Session:
    """The sign in browser, controlled only to read cookies and to close it."""

    def __init__(self, profile: Path, url: str = SIGN_IN, headless=False):
        browser = find_browser()
        if not browser:
            raise SyncError("no_browser")
        profile.mkdir(parents=True, exist_ok=True)
        self.port_file = profile / "DevToolsActivePort"
        self.port_file.unlink(missing_ok=True)
        args = [browser, f"--user-data-dir={profile}", "--remote-debugging-port=0", "--no-first-run",
                "--no-default-browser-check", "--window-size=520,760"]
        if headless:
            args.append("--headless=new")
        if sys.platform == "linux" and os.geteuid() == 0:
            args.append("--no-sandbox")
        self.process = subprocess.Popen([*args, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.address = None

    def _command(self, method: str) -> dict | None:
        if self.address is None:
            try:
                port, path = self.port_file.read_text().split("\n")[:2]
                self.address = f"ws://127.0.0.1:{int(port)}{path}"
            except (OSError, ValueError):
                return None
        try:
            ws = websocket.create_connection(self.address, timeout=8, suppress_origin=True,
                                             http_no_proxy=["127.0.0.1"])
            try:
                ws.send(json.dumps({"id": 1, "method": method}))
                while True:
                    answer = json.loads(ws.recv())
                    if answer.get("id") == 1:
                        return answer.get("result", {})
            finally:
                ws.close()
        except (OSError, websocket.WebSocketException, ValueError):
            return None

    @property
    def closed(self) -> bool:
        # On Windows the first process may hand over to another one, so the browser itself is asked too.
        return self.process.poll() is not None and self._command("Browser.getVersion") is None

    def cookie(self) -> str | None:
        """Cookie header for YouTube Music, or None while nobody is signed in."""
        result = self._command("Storage.getCookies") or {}
        jar = {c["name"]: c["value"] for c in result.get("cookies", [])
               if c["domain"] in (".youtube.com", "music.youtube.com")
               and (c["name"] in WANTED or c["name"].startswith("__Secure-"))}
        if "__Secure-3PAPISID" not in jar or "LOGIN_INFO" not in jar:
            return None
        return "; ".join(f"{k}={v}" for k, v in jar.items())

    def close(self):
        if not self.closed:
            self._command("Browser.close")
            if self.process.poll() is not None:
                return
            try:
                self.process.wait(8)
            except subprocess.TimeoutExpired:
                self.process.terminate()


def sign_in(profile: Path, cancelled, timeout=600) -> str:
    session = Session(profile)
    try:
        end = time.time() + timeout
        while time.time() < end:
            if cancelled() or session.closed:
                raise SyncError("login_cancelled")
            if session.cookie():
                time.sleep(3)                      # let the last redirects set their cookies
                return session.cookie() or ""
            time.sleep(1)
        raise SyncError("login_cancelled")
    finally:
        session.close()


def renew(profile: Path) -> str | None:
    """Opens the saved profile invisibly, so that Google renews the session. No password is needed."""
    if not profile.exists():
        return None
    try:
        session = Session(profile, HOME, headless=True)
    except SyncError:
        return None
    try:
        time.sleep(10)
        return session.cookie()
    finally:
        session.close()
