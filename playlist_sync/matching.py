"""Decides whether two tracks from different services are the same recording."""
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

from .model import Track

# A different version is a different track, so these words must agree on both sides.
VERSIONS = ["sped up", "slowed", "live", "remix", "acoustic", "instrumental", "karaoke", "cover",
            "nightcore", "demo", "extended", "orchestral", "unplugged", "reprise", "acapella", "a cappella"]
VERSION_RE = re.compile(r"\b(" + "|".join(VERSIONS) + r")\b")
SAME_WORD = {"akusticka": "acoustic", "akusticky": "acoustic", "akustik": "acoustic", "zive": "live",
             "rmx": "remix", "remixed": "remix", "reverb": "slowed", "instrumentalni": "instrumental"}
# These words say nothing about which recording it is.
NOISE = re.compile(
    r"\b(remaster(ed)?|official|oficialni|video|videoclip|videoklip|audio|lyrics?|text|visuali[sz]er|feat|ft|"
    r"featuring|prod|explicit|clean|deluxe|mono|stereo|hd|hq|4k|album version|single version|radio edit|"
    r"original mix|bonus track|anniversary|edition|from|music video)\b")
BRACKETS = re.compile(r"[\(\[\{]([^\)\]\}]*)[\)\]\}]")
FEAT = re.compile(r"\s(feat|ft|featuring)\b.*$")
ARTIST_SPLIT = re.compile(r"\s*(?:,|&|;|/|\bfeat\b\.?|\bft\b\.?|\bfeaturing\b|\s[xX]\s|\s+and\s+)\s*")


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").replace("’", "'")).casefold()
    return "".join(c for c in text if not unicodedata.combining(c))


def words(text: str) -> str:
    text = re.sub(r"['`]", "", fold(text)).replace("&", " and ")
    return " ".join(SAME_WORD.get(w, w) for w in re.sub(r"[^\w]+", " ", text).split())


@lru_cache(maxsize=20000)
def clean_title(title: str) -> str:
    """Title without noise such as (Official Video), feat. X or a remaster note."""
    text = fold(title)
    text = BRACKETS.sub(lambda m: " " if NOISE.search(m[1]) and not VERSION_RE.search(words(m[1]))
                        else f" {m[1]} ", text)
    head, *tail = re.split(r"\s+[-–—|]\s+", text)
    keep = [head] + [t for t in tail if VERSION_RE.search(words(t)) or not NOISE.search(t)]
    text = FEAT.sub("", " - ".join(keep))
    return words(text) or words(title)


@lru_cache(maxsize=20000)
def versions(title: str) -> frozenset:
    return frozenset(VERSION_RE.findall(words(title)))


@lru_cache(maxsize=200000)
def ratio(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    best = SequenceMatcher(None, a, b).ratio()
    return max(best, SequenceMatcher(None, " ".join(sorted(a.split())), " ".join(sorted(b.split()))).ratio())


def artist_names(track: Track) -> list[str]:
    out = []
    for name in track.artists:
        for part in [name, *ARTIST_SPLIT.split(name)]:
            part = re.sub(r"^the ", "", re.sub(r" topic$", "", words(part)))
            if part and part not in out:
                out.append(part)
    return out


def readings(track: Track) -> list[tuple[str, list[str]]]:
    """A video is often called "Artist - Title", so that reading is tried too."""
    names = artist_names(track)
    out = [(clean_title(track.title), names)]
    parts = re.split(r"\s+[-–—|]\s+", track.title, maxsplit=1)
    if len(parts) == 2 and words(parts[0]):
        out.append((clean_title(parts[1]), artist_names(Track(None, "", [parts[0]])) + names))
    return out


def latin(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return not letters or sum(c.isascii() for c in letters) * 2 >= len(letters)


def score(a: Track, b: Track) -> float:
    """0 means a different track, otherwise 0 to 1 where higher is a better match."""
    if versions(a.title) != versions(b.title):
        return 0.0
    gap = abs(a.duration - b.duration) if a.duration and b.duration else None
    if gap is not None and gap > 15:
        return 0.0
    best = 0.0
    for title_a, names_a in readings(a):
        for title_b, names_b in readings(b):
            title = ratio(title_a, title_b)
            if title < 0.82 or set(re.findall(r"\d+", title_a)) != set(re.findall(r"\d+", title_b)):
                continue
            artist = max((ratio(x, y) for x in names_a for y in names_b), default=0.0)
            if artist < 0.75:
                # One service may write the name in another alphabet.
                other_script = latin("".join(names_a)) != latin("".join(names_b))
                if not (other_script and title >= 0.95 and gap is not None and gap <= 3):
                    continue
            closeness = 0.6 if gap is None else 1 - gap / 15
            best = max(best, 0.5 * title + 0.3 * artist + 0.2 * closeness)
    if best and max((ratio(x, y) for x in artist_names(a) for y in artist_names(b)), default=0) < 0.75:
        best *= 0.85                             # the artist is only in the title: an upload by somebody else
    return best


def best_match(track: Track, candidates: list[Track]) -> Track | None:
    scored = [(score(track, c), -i, c) for i, c in enumerate(candidates) if c.id]
    top = max(scored, default=(0, 0, None), key=lambda s: s[:2])
    return top[2] if top[0] > 0 else None


class Index:
    """Finds the same track in a whole playlist without comparing every pair."""

    def __init__(self, tracks: list[Track]):
        self.buckets: dict[str, list[Track]] = {}
        for track in tracks:
            for key in self._keys(track):
                self.buckets.setdefault(key, []).append(track)

    @staticmethod
    def _keys(track: Track) -> set[str]:
        keys = set()
        for title, names in readings(track):
            keys.add("t:" + title)
            keys.update("a:" + n for n in names)
        return keys

    def find(self, track: Track, taken: set[int]) -> Track | None:
        seen, best = set(), (0.0, None)
        for key in self._keys(track):
            for other in self.buckets.get(key, []):
                if id(other) in seen or id(other) in taken:
                    continue
                seen.add(id(other))
                value = score(track, other)
                if value > best[0]:
                    best = (value, other)
        return best[1]


def search_text(track: Track) -> tuple[str, str]:
    """Cleaned title and main artist, ready for a search box."""
    title = BRACKETS.sub(lambda m: "" if NOISE.search(fold(m[1])) and not VERSION_RE.search(words(m[1]))
                         else m[0], track.title)
    head, *tail = re.split(r"\s+[-–—|]\s+", title)
    title = " - ".join([head] + [t for t in tail if VERSION_RE.search(words(t)) or not NOISE.search(fold(t))])
    title = re.sub(r"\s(feat|ft|featuring)\b.*$", "", title, flags=re.I).strip() or track.title
    artist = re.sub(r" - Topic$", "", track.artists[0]) if track.artists else ""
    return title, artist
