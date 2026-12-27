import argparse
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(prog="PlaylistSync")
    parser.add_argument("--background", action="store_true", help="start without a window")
    parser.add_argument("--cloud", metavar="STATE_FILE", help="one run for GitHub Actions")
    parser.add_argument("--selftest", metavar="REPORT", help="check a finished build and write the result to a file")
    args = parser.parse_args()
    if args.cloud:
        from .cloud import main as cloud
        return cloud(args.cloud)
    if args.selftest:
        return selftest(Path(args.selftest))

    from . import autostart, browser
    from .server import PORT, Server
    from .store import Store, data_dir, write_private

    folder = data_dir()
    window = folder / "window-profile"
    running = folder / "address.txt"
    if alive(running):
        if not args.background:
            browser.open_app_window(running.read_text("utf-8"), window)
        return 0
    if sys.platform == "darwin" and getattr(sys, "frozen", False) and not args.background:
        # macOS ignores a second click on a running app, so the lasting part runs as its own process.
        running.unlink(missing_ok=True)
        subprocess.Popen(autostart.command(), start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            time.sleep(0.5)
            if alive(running):
                browser.open_app_window(running.read_text("utf-8"), window)
                return 0
        return 1
    store = Store(folder)
    server = None
    for port in range(PORT, PORT + 5):         # Spotify accepts any port on this computer
        try:
            server = Server(store, port)
            break
        except OSError:
            continue
    if server is None:
        return 1
    write_private(running, server.address)
    if store.data["settings"]["autostart"]:
        try:
            autostart.set_autostart(True)      # the file may have been moved since last time
        except OSError:
            pass
    threading.Thread(target=server.service.clock, daemon=True).start()
    threading.Thread(target=leave_when_useless, args=(server,), daemon=True).start()
    if not args.background:
        threading.Timer(0.3, browser.open_app_window, (server.address, window)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    running.unlink(missing_ok=True)
    return 0


def alive(running: Path) -> bool:
    """Is a copy of this program already running and does it answer?"""
    try:
        base, token = running.read_text("utf-8").split("#")
        request = urllib.request.Request(base + "api/state", headers={"X-Token": token})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=3) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def leave_when_useless(server):
    """With the window closed and automatic sync off there is no reason to keep running."""
    while True:
        time.sleep(20)
        s = server.service
        if time.time() - server.seen > 180 and s.next_run() is None and not s.running and not s.yt_login["busy"]:
            server.stop_soon()
            return


def selftest(report: Path) -> int:
    import json
    import tempfile
    import traceback
    result, code = {}, 0
    try:
        from .server import Server
        from .store import Store, seal, unseal
        from .ytm import YouTubeMusic
        assert unseal(seal({"a": "ž"})) == {"a": "ž"}
        with tempfile.TemporaryDirectory() as tmp:
            server = Server(Store(Path(tmp)), 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            for path in ("/", "/app.js"):
                with urllib.request.urlopen(f"http://127.0.0.1:{server.port}{path}", timeout=10) as r:
                    assert r.status == 200 and len(r.read()) > 1000
            server.shutdown()
        YouTubeMusic(None)
        from ytmusicapi import YTMusic         # its language files must be inside the build
        import gettext, ytmusicapi
        gettext.translation("base", localedir=Path(ytmusicapi.__file__).parent / "locales", languages=["en"])
        from . import browser
        result = {"ok": True, "browser": browser.find_browser()}
    except Exception:
        result, code = {"ok": False, "error": traceback.format_exc()}, 1
    report.write_text(json.dumps(result), "utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main())
