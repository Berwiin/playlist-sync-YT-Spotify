"""Start with the computer for the current user only. No administrator rights are needed."""
import os
import subprocess
import sys
from pathlib import Path

NAME = "PlaylistSync"


def command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--background"]
    return [sys.executable, "-m", "playlist_sync", "--background"]


def _file() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library/LaunchAgents/com.playlistsync.app.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart/playlistsync.desktop"


def set_autostart(on: bool):
    if sys.platform == "win32":
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            if on:
                winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, subprocess.list2cmdline(command()))
            else:
                try:
                    winreg.DeleteValue(key, NAME)
                except FileNotFoundError:
                    pass
        return
    path = _file()
    if not on:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        import plistlib
        path.write_bytes(plistlib.dumps({"Label": "com.playlistsync.app", "ProgramArguments": command(),
                                         "RunAtLoad": True, "ProcessType": "Background"}))
    else:
        path.write_text(f"[Desktop Entry]\nType=Application\nName={NAME}\nExec=" +
                        " ".join(f'"{c}"' for c in command()) + "\n")
