"""The web version is a second implementation of the same rules, so both are fed the same input."""
import json
import random
import runpy
import shutil
import subprocess
from pathlib import Path

import pytest

from playlist_sync import __version__
from playlist_sync.engine import empty_state, sync_pair
from playlist_sync.matching import score, search_text
from playlist_sync.model import SyncError, Track
from test_core import Fake

ROOT = Path(__file__).parent.parent
TITLES = ["Hello", "Hello (Live)", "Hello - Remastered 2011", "Hello (feat. Someone) [Official Video]", "Tři citrónky", "Tri citronky",
          "Another Brick in the Wall, Pt. 2", "Another Brick in the Wall, Pt. 1", "Faded (Tiesto Remix)", "Faded (Dash Berlin Remix)",
          "Drake - One Dance", "One Dance", "Группа крови", "(I Can’t Get No) Satisfaction", "(I Can't Get No) Satisfaction", "Straße",
          "Živě", "Song - Akustická verze", "Don't Stop Me Now", "Dont Stop Me Now - 2011 Mix", "24/7", "夜に駆ける", "AC/DC – Thunderstruck",
          "Thunderstruck", "constructor", "", "Halo 😀", "A | B", "Song (Sped Up)", "Rock & Roll", "Rock and Roll", "Go Easy (from GTAVI: The Album)"]
ARTISTS = [["Queen"], ["Drake", "Wizkid"], ["Drake & Wizkid"], ["Hana Vondráčková"], ["Hana Vondrackova"], ["Kino"], ["Кино"], ["AC/DC"],
           ["The Beatles"], ["Beatles - Topic"], ["Tyler, The Creator"], ["A x B"], [], ["YOASOBI"], ["Some Channel"]]


def run_node(data):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    out = subprocess.run([node, str(ROOT / "tests" / "web_runner.mjs")], input=json.dumps(data), capture_output=True, text=True,
                         encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_same_window_and_version():
    page = runpy.run_path(str(ROOT / "tools/build_web.py"))["page"]
    assert (ROOT / "docs/index.html").read_text("utf-8") == page()
    assert (ROOT / "docs/app.js").read_bytes().replace(b"\r", b"") == (ROOT / "playlist_sync/web/app.js").read_bytes().replace(b"\r", b"")
    assert f'const VERSION = "{__version__}"' in (ROOT / "docs/backend.js").read_text("utf-8")


def test_matching_gives_the_same_scores():
    rng = random.Random(5)
    tracks = [Track("x", t, rng.choice(ARTISTS), rng.choice([None, 200, 202, 210, 230])) for t in TITLES for _ in range(4)]
    pairs = [(a, b) for a in tracks for b in rng.sample(tracks, 60)]
    simple = [{"id": "x", "title": t.title, "artists": t.artists, "duration": t.duration} for t in tracks]
    where = {id(t): i for i, t in enumerate(tracks)}
    answer = run_node({"tracks": simple, "pairs": [[where[id(a)], where[id(b)]] for a, b in pairs]})
    for (a, b), got in zip(pairs, answer["scores"], strict=True):
        assert got == pytest.approx(score(a, b), abs=1e-9), (a, b)
    assert sum(1 for s in answer["scores"] if s) > 100
    assert [tuple(x) for x in answer["search"]] == [search_text(t) for t in tracks]


def test_sync_makes_the_same_decisions():
    rng, games, expected = random.Random(7), [], []
    for _ in range(150):
        n = 30
        sp, yt, state = Fake("sp", range(n)), Fake("yt", range(n)), empty_state()
        missing = rng.sample(range(n), 3)
        for m in missing:
            del yt.catalogue[m]
        game = {"n": n, "missing": missing, "rounds": []}
        results = []
        for r in range(5):
            for f in (sp, yt):
                pool = list(f.catalogue)
                loss = rng.choice([0, 0, 0.1, 1])
                f.items = [i for i in f.items if rng.random() > loss] + rng.sample(pool, rng.randint(0, 6))
            pair = {"sp": "S", "yt": "Y", "mode": rng.choice(["both", "both", "sp2yt", "yt2sp"]), "deletes": rng.random() < 0.6}
            allow = rng.random() < 0.3
            game["rounds"].append({"sp": list(sp.items), "yt": list(yt.items), "pair": pair, "allow": allow})
            try:
                done = sync_pair(pair, state, {"sp": sp, "yt": yt}, settle=0, allow_mass=allow, now=lambda r=r: 1e6 * (r + 1))
            except SyncError as e:
                done = {"code": e.code, **e.info}
            results.append({"done": done, "sp": list(sp.items), "yt": list(yt.items)})
        games.append(game)
        expected.append(results)
    answer = run_node({"games": games})["games"]
    assert answer == expected
    assert any(r["done"].get("code") == "brake" for g in expected for r in g)
    assert any(r["done"].get("removed_sp") for g in expected for r in g)
