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


def embed(rows, **page):
    data = {"props": {"pageProps": page or {"state": {"data": {"entity": {"title": "Léto", "trackList": rows}}}}}}
    a = Answer()
    a.text = '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + "</script>"
    return a


def line(n, artist="A"):
    return {"uri": f"spotify:track:t{n}", "title": f"Song number {n}", "subtitle": artist, "duration": 100_000 + n * 1000}


@pytest.fixture
def page(monkeypatch):
    box = {}
    monkeypatch.setattr(spotify.requests, "get", lambda url, **kw: box["answer"])
    return box


def test_public_playlist(page):
    page["answer"] = embed([line(1, "Tyler, The Creator,\u00a0Kali\u00a0Uchis"), {"uri": "spotify:episode:e", "title": "Podcast"}])
    client = spotify.SpotifyPublic()
    tracks = client.read("P")
    assert [(t.id, t.artists, t.duration) for t in tracks] == [("t1", ["Tyler, The Creator", "Kali Uchis"], 101)]
    assert client.name("P") == "Léto" and not client.partial


def test_public_playlist_errors(page):
    broken = Answer()
    broken.text = "<html>"
    for answer, code in ((Answer(404), "not_public"), (embed([], status=404), "not_public"), (broken, "spotify_changed"),
                         (embed([], state={"data": {"entity": {"title": "x"}}}), "spotify_changed")):
        page["answer"] = answer
        with pytest.raises(spotify.SyncError) as e:
            spotify.SpotifyPublic().read("P")
        assert e.value.code == code
    with pytest.raises(spotify.SyncError):
        spotify.SpotifyPublic().add("P", ["x"])


def test_link_forms():
    key = "37i9dQZF1DXcBWIGoYBM5M"
    for text in (key, f"https://open.spotify.com/playlist/{key}?si=1", f"https://open.spotify.com/intl-cs/playlist/{key}", f"spotify:playlist:{key}"):
        assert spotify.playlist_id(text) == key
    for text in ("", "https://open.spotify.com/album/" + key, "https://open.spotify.com/playlist/short"):
        with pytest.raises(spotify.SyncError):
            spotify.playlist_id(text)


def test_free_sync_never_deletes_what_slid_past_the_first_hundred(page):
    from playlist_sync.engine import empty_state, sync_pair
    from test_core import Fake
    yt, state = Fake("yt", range(200)), empty_state()
    yt.catalogue = {n: Track(f"yt{n}", f"Song number {n}", ["A"], 100 + n) for n in range(200)}
    pair = {"sp": "S", "yt": "Y", "mode": "sp2yt", "deletes": True}

    def go(numbers):
        page["answer"] = embed([line(n) for n in numbers])
        return sync_pair(pair, state, {"sp": spotify.SpotifyPublic(), "yt": yt}, settle=0)
    assert go(range(100))["added_yt"] == 100
    done = go([150, *range(99)])                            # a new first song pushed number 99 out of sight
    assert done["removed_yt"] == 0 and done["added_yt"] == 1 and 99 in yt.items
    assert go([150, *range(1, 98)])["removed_yt"] == 3      # shorter than the limit, so removals are real again


def test_free_mode_in_the_app(page, tmp_path, monkeypatch):
    from playlist_sync.service import Service
    from playlist_sync.store import Store
    from test_core import Fake
    s = Service(Store(tmp_path), "http://127.0.0.1:1/callback")
    yt = Fake("yt", range(9))
    yt.create = lambda name: "NEW"
    monkeypatch.setattr(s, "_youtube", lambda: yt)
    monkeypatch.setattr(cloud, "YouTubeMusic", lambda headers: yt)
    s.spotify_free()
    page["answer"] = embed([line(1, "Artist 1"), line(2, "Artist 2")])
    s.save_pair({"sp": "spotify:playlist:" + "a" * 22, "yt": "", "mode": "both"})
    pair = s.view()["pairs"][0]
    assert (pair["mode"], pair["sp_name"], pair["yt_name"], pair["yt"]) == ("sp2yt", "Léto", "Léto", "NEW")
    s.save_pair({"id": pair["id"], "mode": "both", "deletes": False})
    assert s.view()["pairs"][0]["mode"] == "sp2yt"
    s.store.set_secret("youtube", {"cookie": "c"})
    s.cloud_free()
    monkeypatch.setenv("SYNC_CONFIG", s.cloud_text)
    assert cloud.main(str(tmp_path / "m.bin")) == 0 and yt.items == [1, 2]
