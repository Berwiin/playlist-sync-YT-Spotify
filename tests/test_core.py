import pytest

from playlist_sync.engine import Brake, empty_state, sync_pair
from playlist_sync.matching import best_match, score, search_text
from playlist_sync.model import RateLimited, Track

T = lambda title, artist, sec=200, id="x": Track(id, title, [artist] if isinstance(artist, str) else artist, sec)


@pytest.mark.parametrize("a,b", [
    (T("Bohemian Rhapsody - Remastered 2011", "Queen", 354), T("Bohemian Rhapsody", "Queen", 355)),
    (T("One Dance", ["Drake", "Wizkid", "Kyla"], 173), T("One Dance (feat. Wizkid & Kyla)", "Drake", 174)),
    (T("Tři citrónky", "Hana Vondráčková", 180), T("Tri citronky", "Hana Vondrackova", 182)),
    (T("Lose Yourself", "Eminem", 326), T("Eminem - Lose Yourself (Official Video)", "SomeChannel", 322)),
    (T("The Sound of Silence", "Simon & Garfunkel", 185), T("The Sound of Silence", ["Simon & Garfunkel"], 186)),
    (T("Come Together", "The Beatles", 259), T("Come Together (Remastered 2009)", "Beatles", 260)),
    (T("Группа крови", "Kino", 285), T("Группа крови", "Кино", 286)),
    (T("(I Can't Get No) Satisfaction", "The Rolling Stones", 222), T("(I Can’t Get No) Satisfaction", "The Rolling Stones", 223)),
    (T("Hello", "Adele", None), T("Hello", "Adele", 295)),
    (T("Levels - Radio Edit", "Avicii", 199), T("Levels (Radio Edit)", "Avicii", 200)),
])
def test_same(a, b):
    assert score(a, b) > 0 and score(b, a) > 0


@pytest.mark.parametrize("a,b", [
    (T("Hello", "Adele", 295), T("Hello", "Lionel Richie", 250)),
    (T("Hello", "Adele", 295), T("Hello", "Lionel Richie", 294)),
    (T("Creep", "Radiohead", 238), T("Creep (Acoustic)", "Radiohead", 240)),
    (T("Creep", "Radiohead", 238), T("Creep (Live at Glastonbury)", "Radiohead", 240)),
    (T("Another Brick in the Wall, Pt. 1", "Pink Floyd", 190), T("Another Brick in the Wall, Pt. 2", "Pink Floyd", 192)),
    (T("Blinding Lights", "The Weeknd", 200), T("Blinding Lights (Sped Up)", "The Weeknd", 190)),
    (T("Faded (Tiesto Remix)", "Alan Walker", 210), T("Faded (Dash Berlin Remix)", "Alan Walker", 212)),
    (T("Song", "A", 200), T("Song", "A", 260)),
])
def test_different(a, b):
    assert score(a, b) == 0 and score(b, a) == 0


def test_official_upload_beats_a_copy():
    copy, real = T("Drake - One Dance", "Random Channel", 173, "copy"), T("One Dance (Official Video)", "Drake", 178, "real")
    assert best_match(T("One Dance", ["Drake", "Wizkid"], 173), [copy, real]).id == "real"


def test_search_text():
    assert search_text(T("Come Together - Remastered 2009", "The Beatles")) == ("Come Together", "The Beatles")
    assert search_text(T("Creep (Live) (Official Video)", "Radiohead")) == ("Creep (Live)", "Radiohead")


class Fake:
    """A service with a catalogue and one playlist. IDs carry the side so that a mix up shows."""

    def __init__(self, side, catalogue, items=(), swap=None):
        self.side, self.items = side, list(items)
        self.catalogue = {n: Track(f"{side}{n}", f"Song number {n}", [f"Artist {n}"], 100 + n) for n in catalogue}
        self.swap, self.searches, self.limit, self.lose = swap or {}, 0, None, set()

    def read(self, _):
        return [self.catalogue[n] for n in self.items]

    def find(self, track):
        self.searches += 1
        if self.limit is not None and self.searches > self.limit:
            raise RateLimited(self.side, 999)
        n = int(track.title.split()[-1])
        return self.catalogue.get(n)

    def add(self, _, ids):
        for i in ids:
            assert i.startswith(self.side)
            n = int(i[2:])
            if n not in self.lose:
                self.items.append(n)
                if n in self.swap:        # the service stores a different ID than the one we sent
                    self.catalogue[n] = Track(self.swap[n], f"Song number {n}", [f"Artist {n}"], 100 + n)

    def remove(self, _, tracks):
        gone = {t.id for t in tracks}
        self.items = [n for n in self.items if self.catalogue[n].id not in gone]


def go(sp, yt, state, **pair):
    allow = pair.pop("allow", False)
    return sync_pair({"sp": "S", "yt": "Y", "mode": "both", **pair}, state, {"sp": sp, "yt": yt}, settle=0, allow_mass=allow)


def world(a=(), b=(), n=60, **kw):
    return Fake("sp", range(n), a), Fake("yt", range(n), b, **kw), empty_state()


def test_union_then_stable():
    sp, yt, st = world([1, 2, 3], [3, 4])
    r = go(sp, yt, st)
    assert (sorted(sp.items), sorted(yt.items)) == ([1, 2, 3, 4], [1, 2, 3, 4])
    assert (r["added_sp"], r["added_yt"]) == (1, 2)
    before = sp.searches + yt.searches
    r = go(sp, yt, st)
    assert not any(r.values()) and sp.searches + yt.searches == before


def test_new_tracks_go_both_ways():
    sp, yt, st = world([1], [1])
    go(sp, yt, st)
    sp.items.append(7); yt.items.append(8)
    go(sp, yt, st)
    assert sorted(sp.items) == sorted(yt.items) == [1, 7, 8]


def test_delete_travels_only_when_on():
    sp, yt, st = world([1, 2, 3], [1, 2, 3])
    go(sp, yt, st)
    sp.items.remove(2)
    go(sp, yt, st)
    assert sp.items == [1, 3] and yt.items == [1, 2, 3]      # kept, and not pushed back
    go(sp, yt, st, deletes=True)
    assert yt.items == [1, 2, 3]                             # switching it on is not retroactive
    yt.items.remove(3)
    go(sp, yt, st, deletes=True)
    assert sp.items == [1]


def test_one_way():
    sp, yt, st = world([1, 2], [5])
    go(sp, yt, st, mode="sp2yt", deletes=True)
    assert sp.items == [1, 2] and sorted(yt.items) == [1, 2, 5]
    yt.items.remove(1)
    go(sp, yt, st, mode="sp2yt", deletes=True)
    assert sp.items == [1, 2] and sorted(yt.items) == [1, 2, 5]
    sp.items.remove(2)
    go(sp, yt, st, mode="sp2yt", deletes=True)
    assert sorted(yt.items) == [1, 5]


@pytest.mark.parametrize("deletes", [True, False])
def test_brake_on_outage(deletes):
    sp, yt, st = world(range(40), range(40))
    go(sp, yt, st)
    yt.items = []
    with pytest.raises(Brake):
        go(sp, yt, st, deletes=deletes)
    assert len(sp.items) == 40
    yt.items = list(range(40))
    assert not any(go(sp, yt, st, deletes=deletes).values())
    yt.items = [1]
    go(sp, yt, st, deletes=True, allow=True)
    assert sp.items == [1]


def test_swapped_id_is_not_a_removal():
    sp, yt, st = world([1, 2, 3, 4], [], swap={2: "ytOTHER"})
    go(sp, yt, st, deletes=True)
    r = go(sp, yt, st, deletes=True)
    assert sp.items == [1, 2, 3, 4] and sorted(yt.items) == [1, 2, 3, 4] and not any(r.values())
    yt.catalogue[3] = Track("ytLATER", "Song number 3", ["Artist 3"], 103)
    go(sp, yt, st, deletes=True)
    assert sp.items == [1, 2, 3, 4] and sorted(yt.items) == [1, 2, 3, 4]


def test_greyed_out_track_is_not_a_removal():
    sp, yt, st = world([1, 2, 3], [1, 2, 3])
    go(sp, yt, st)
    yt.catalogue[2] = Track(None, "Song number 2", ["Artist 2"], 102)
    r = go(sp, yt, st, deletes=True)
    assert sp.items == [1, 2, 3] and not any(r.values())


def test_not_found_is_reported_and_not_searched_again():
    sp, yt, st = world([1, 2], [])
    del yt.catalogue[2]
    assert go(sp, yt, st)["missing"] == 1
    n = yt.searches
    go(sp, yt, st)
    assert yt.searches == n


def test_limit_keeps_finished_work():
    sp, yt, st = world(range(50), [])
    yt.limit = 30
    with pytest.raises(RateLimited):
        go(sp, yt, st)
    assert len(yt.items) == 30
    yt.limit = None
    go(sp, yt, st)
    assert sorted(yt.items) == list(range(50))


def test_silently_lost_addition_never_deletes_source():
    sp, yt, st = world([1, 2], [])
    yt.lose = {2}
    for _ in range(5):
        go(sp, yt, st, deletes=True)
    assert sp.items == [1, 2] and yt.items == [1] and len(st["failed"]) == 1


def test_duplicates_in_playlist():
    sp, yt, st = world([1, 1, 2], [])
    go(sp, yt, st, deletes=True)
    go(sp, yt, st, deletes=True)
    assert sorted(yt.items) == [1, 2] and sp.items == [1, 1, 2]
