"""Makes the web version in docs/ from the window of the desktop program. Run it after every change there."""
from pathlib import Path

ROOT = Path(__file__).parent.parent
HEAD = ("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; "
        "img-src data:; base-uri 'none'; form-action 'none'; connect-src https://api.spotify.com https://accounts.spotify.com "
        "https://www.googleapis.com\">\n<meta name=\"referrer\" content=\"no-referrer\"><meta name=\"description\" content=\"Spotify ⇄ YouTube Music\">\n<title>")
SCRIPTS = ('<noscript>Playlist Sync potřebuje JavaScript. / Playlist Sync needs JavaScript.</noscript>'
           '<script type="module" src="backend.js"></script><script defer src="app.js"></script>')


def page() -> str:
    text = (ROOT / "playlist_sync/web/index.html").read_text("utf-8")
    assert text.count("<title>") == 1 and text.count('<script src="/app.js"></script>') == 1
    return text.replace("<title>", HEAD).replace('<script src="/app.js"></script>', SCRIPTS)


if __name__ == "__main__":
    (ROOT / "docs/index.html").write_text(page(), "utf-8", newline="\n")
    (ROOT / "docs/app.js").write_bytes((ROOT / "playlist_sync/web/app.js").read_bytes())
