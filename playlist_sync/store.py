"""Local data. Everything about the user lives here and never next to the program."""
import base64
import json
import os
import sys
import threading
from pathlib import Path


def data_dir() -> Path:
    if custom := os.environ.get("PLAYLISTSYNC_DATA"):
        path = Path(custom)
    elif sys.platform == "win32":
        path = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "PlaylistSync"
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "PlaylistSync"
    else:
        path = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "PlaylistSync"
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform != "win32":
        path.chmod(0o700)
    return path


def write_private(path: Path, text: str):
    """Atomic write that only the current user can read."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _dpapi(data: bytes, protect: bool) -> bytes:
    """Windows encryption tied to the signed in Windows user."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data, len(data))
    source, result = Blob(len(data), buffer), Blob()
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    call = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not call(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise OSError("DPAPI")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(result.data, ctypes.c_void_p))


def seal(value: dict) -> str:
    raw = json.dumps(value).encode()
    if sys.platform == "win32":
        return "dpapi:" + base64.b64encode(_dpapi(raw, True)).decode()
    return "plain:" + base64.b64encode(raw).decode()


def unseal(text: str) -> dict:
    kind, _, body = text.partition(":")
    raw = base64.b64decode(body)
    return json.loads(_dpapi(raw, False) if kind == "dpapi" else raw)


DEFAULTS = {"settings": {"auto": True, "hours": 12, "autostart": False, "lang": None}, "pairs": [],
            "accounts": {}, "states": {}, "last_try": 0, "last_ok": 0}


class Store:
    def __init__(self, folder: Path | None = None):
        self.dir = folder or data_dir()
        self.lock = threading.RLock()
        self.data = json.loads(json.dumps(DEFAULTS))
        self.secrets: dict = {}
        self.damaged = False
        try:
            loaded = json.loads((self.dir / "data.json").read_text("utf-8"))
            settings = {**self.data["settings"], **loaded.get("settings", {})}
            self.data.update(loaded, settings=settings)
        except FileNotFoundError:
            pass
        except ValueError:
            os.replace(self.dir / "data.json", self.dir / "data.damaged.json")
            self.damaged = True
        try:
            self.secrets = unseal((self.dir / "secrets.bin").read_text("utf-8"))
        except FileNotFoundError:
            pass
        except (ValueError, OSError):
            self.damaged = True              # for example copied from another Windows account

    def save(self):
        with self.lock:
            write_private(self.dir / "data.json", json.dumps(self.data, ensure_ascii=False))

    def set_secret(self, name: str, value):
        with self.lock:
            if value is None:
                self.secrets.pop(name, None)
            else:
                self.secrets[name] = value
            write_private(self.dir / "secrets.bin", seal(self.secrets))
