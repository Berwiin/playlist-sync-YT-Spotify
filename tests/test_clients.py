import json

import pytest

from playlist_sync import cloud, spotify
from playlist_sync.model import NeedLogin, Track
from playlist_sync.store import seal, unseal


class Answer:
    def __init__(self, status=200, body=None, headers=None):
        self.status_code, self.body, self.headers = status, body or {}, headers or {}
        self.ok, self.content, self.text = status < 400, b"x", json.dumps(body)

    def json(self):
        return self.body


@pytest.fixture
def net(monkeypatch):
    calls, queue = [], []

    def request(method, url, **kw):
        calls.append((method, url.replace(spotify.API, ""), kw))
        return queue.pop(0)
    monkeypatch.setattr(spotify.requests, "request", request)
    monkeypatch.setattr(spotify.requests, "post", lambda url, **kw: request("POST", url, **kw))
    monkeypatch.setattr(spotify.time, "sleep", lambda s: None)
    return calls, queue


TOKEN = {"client_id": "c", "access": "old", "until": 9e12, "refresh": "r1"}


def row(n):
    return {"item": {"id": f"s{n}", "type": "track", "name": f"N{n}", "artists": [{"name": "A"}], "duration_ms": 1000}}


def test_read_pages_and_skips_local_and_podcasts(net):
    calls, queue = net
    queue += [Answer(body={"items": [row(1), {"item": None}, {"is_local": True, **row(2)}], "next": "x"}),
              Answer(body={"items": [row(3), {"item": {"type": "episode", "id": "e"}}], "next": None})]
    assert [t.id for t in spotify.Spotify(TOKEN).read("P")] == ["s1", "s3"]
    assert calls[1][2]["params"]["offset"] == 50


def test_expired_token_is_renewed_once_and_rotated_token_is_kept(net):
    calls, queue = net
    saved = []
    queue += [Answer(401), Answer(body={"access_token": "new", "expires_in": 3600, "refresh_token": "r2"}),
              Answer(body={"id": "me"})]
    assert spotify.Spotify(TOKEN, saved.append).me()["name"] == "me"
    assert saved[0]["refresh"] == "r2" and calls[2][2]["headers"]["Authorization"] == "Bearer new"
    queue += [Answer(401), Answer(400, {"error": "invalid_grant"})]
    with pytest.raises(NeedLogin):
        spotify.Spotify(TOKEN).me()


def test_write_shapes(net):
    calls, queue = net
    queue += [Answer(), Answer()]
    s = spotify.Spotify(TOKEN)
    s.add("P", ["a"])
    s.remove("P", [Track("a", "", [])])
    assert calls[0][:2] == ("POST", "/playlists/P/items") and calls[0][2]["json"] == {"uris": ["spotify:track:a"]}
    assert calls[1][:2] == ("DELETE", "/playlists/P/items")
    assert calls[1][2]["json"] == {"items": [{"uri": "spotify:track:a"}]}


def test_vault():
    assert unseal(seal({"a": "ž"})) == {"a": "ž"}


def test_cloud_run_keeps_encrypted_memory_and_prints_no_names(monkeypatch, tmp_path, capsys):
    from test_core import Fake
    from playlist_sync import engine
    sp, yt = Fake("sp", range(9), [1, 2]), Fake("yt", range(9), [2, 3])
    monkeypatch.setattr(cloud, "Spotify", lambda token, cb: (cb({**token, "refresh": "rotated"}), sp)[1])
    monkeypatch.setattr(cloud, "YouTubeMusic", lambda headers: yt)
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    pair = {"id": "p1", "sp": "S", "yt": "Y", "mode": "both", "deletes": True, "sp_name": "Tajne"}
    monkeypatch.setenv("SYNC_CONFIG", cloud.pack(TOKEN, {"cookie": "c"}, [pair]))
    path = tmp_path / "state" / "memory.bin"
    assert cloud.main(str(path)) == 0
    assert sorted(sp.items) == sorted(yt.items) == [1, 2, 3]
    sp.items.remove(1)
    assert cloud.main(str(path)) == 0
    assert sorted(yt.items) == [2, 3]                       # the second run remembered the first
    assert b"Song" not in path.read_bytes() and b"rotated" not in path.read_bytes()
    out = capsys.readouterr().out
    assert "Song" not in out and "Tajne" not in out and "added_sp 1" in out
