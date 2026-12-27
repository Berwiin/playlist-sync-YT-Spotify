"""Starts a finished build the way a user does and talks to it over its local address."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

folder = Path(tempfile.mkdtemp())
env = {**os.environ, "PLAYLISTSYNC_DATA": str(folder)}
program = str(Path(sys.argv[1]).resolve())
process = subprocess.Popen([program, "--background"], env=env)
file = folder / "address.txt"
for _ in range(120):
    if file.exists() and file.stat().st_size:
        break
    time.sleep(0.5)
base, token = file.read_text("utf-8").split("#")


def call(path, body=None):
    request = urllib.request.Request(base + path, headers={"X-Token": token},
                                     data=None if body is None else json.dumps(body).encode())
    return json.load(urllib.request.urlopen(request, timeout=20))


state = call("api/state")
assert state["accounts"] == {} and state["pairs"] == [], "a fresh start must hold no account"
assert "error" not in call("api/settings", {"autostart": True, "hours": 24})
if sys.platform == "win32":
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
        print("autostart:", winreg.QueryValueEx(key, "PlaylistSync")[0])
call("api/settings", {"autostart": False})
assert subprocess.run([program, "--background"], env=env, timeout=60).returncode == 0, "second start"
call("api/quit", {})
process.wait(40)
print("real start works, version", state["version"])
