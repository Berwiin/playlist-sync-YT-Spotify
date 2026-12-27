"""Two way sync of one playlist pair.

The engine remembers which track on one side belongs to which track on the other ("links").
Without that memory it could not tell a track you added from a track you removed.
"""
import time

from .matching import Index
from .model import SyncError, Track

RETRY_NOT_FOUND = 7 * 24 * 3600
BATCH = 25
OTHER = {"sp": "yt", "yt": "sp"}


class Brake(SyncError):
    """Too many tracks vanished at once. That is usually an outage, not a decision."""

    def __init__(self, side: str, count: int, total: int):
        super().__init__("brake", side=side, count=count, total=total)


def empty_state() -> dict:
    return {"links": [], "failed": {}}


def allowed_from(mode: str, side: str) -> bool:
    return mode == "both" or mode == f"{side}2{OTHER[side]}"


def sync_pair(pair: dict, state: dict, sides: dict, *, emit=lambda *a, **k: None, save=lambda: None,
              stopped=lambda: False, allow_mass=False, now=time.time, settle=4.0) -> dict:
    """Changes `state` in place and returns the counts of what was done."""
    links, failed = state.setdefault("links", []), state.setdefault("failed", {})
    done = {"added_sp": 0, "added_yt": 0, "removed_sp": 0, "removed_yt": 0, "missing": 0}
    mode, lists = pair.get("mode", "both"), {}
    ids = {"sp": pair["sp"], "yt": pair["yt"]}
    for side in ("sp", "yt"):
        emit("reading", side=side)
        lists[side] = sides[side].read(ids[side])
    present = {s: {t.id: t for t in lists[s] if t.id} for s in lists}

    # 1. Compare what we remember with what is there now.
    keep, vanished, readd = [], [], {"sp": [], "yt": []}
    linked = {s: {l[s] for l in links} for s in lists}
    loose = {s: [t for t in lists[s] if not t.id or t.id not in linked[s]] for s in lists}
    index = {s: Index(loose[s]) for s in lists}
    taken: set[int] = set()
    for link in links:
        here = {s: link[s] in present[s] for s in lists}
        if not any(here.values()):
            continue
        if all(here.values()):
            link["ok"], link["gone"] = True, None
            keep.append(link)
            continue
        side = "sp" if not here["sp"] else "yt"
        # Services sometimes swap the ID of a track. The same song under a new ID was not removed.
        twin = index[side].find(present[OTHER[side]][link[OTHER[side]]], taken)
        if twin:
            taken.add(id(twin))
            if twin.id:
                link[side], link["ok"], link["gone"] = twin.id, True, None
            keep.append(link)
        elif link.get("gone"):
            keep.append(link)
        elif getattr(sides[side], "partial", False):
            keep.append(link)                 # only a part of the playlist is visible, so nothing proves a removal
        elif not link.get("ok"):
            # We added it, but the service never showed it. Try once more, then give up.
            link["tries"] = link.get("tries", 0) + 1
            if link["tries"] > 1:
                failed[f"{OTHER[side]}:{link[OTHER[side]]}"] = {
                    "title": link["title"], "artist": link["artist"], "at": now()}
            else:
                readd[side].append(link)
                keep.append(link)
        else:
            vanished.append((side, link))
            keep.append(link)

    for side in ("sp", "yt"):
        count = sum(1 for s, _ in vanished if s == side)
        total = sum(1 for l in links if l.get("ok") and not l.get("gone"))
        if not allow_mass and count and ((count >= 10 and count > total * 0.25) or (count >= 3 and count == total)):
            raise Brake(side, count, total)

    # 2. Removals, only where the direction and the setting allow it.
    remove = {"sp": [], "yt": []}
    for side, link in vanished:
        if not allowed_from(mode, side):
            readd[side].append(link)          # one way mirror: put it back on the target
        elif pair.get("deletes"):
            remove[OTHER[side]].append(link)
        else:
            link["gone"] = side               # remember it, so that it is not added again
    for side, victims in remove.items():
        dropped = {id(l) for l in victims}
        still_used = {l[side] for l in keep if id(l) not in dropped}
        targets = {l[side]: present[side][l[side]] for l in victims if l[side] not in still_used}
        if targets:
            emit("removing", side=side, count=len(targets))
            wanted = [t for t in lists[side] if t.id in targets]
            sides[side].remove(ids[side], wanted)
            done[f"removed_{side}"] += len(targets)
            for key in targets:
                present[side].pop(key, None)
        keep = [l for l in keep if id(l) not in dropped]
    links[:] = keep
    save()

    # 3. New tracks. First pair up what both playlists already have.
    linked = {s: {l[s] for l in links} for s in lists}
    fresh = {s: [t for t in lists[s] if t.id in present[s] and t.id not in linked[s]] for s in lists}
    index, taken = Index(fresh["yt"]), set()
    for track in fresh["sp"]:
        twin = index.find(track, taken)
        if twin and twin.id not in linked["yt"] and track.id not in linked["sp"]:
            taken.add(id(twin))
            links.append(_link(track.id, twin.id, track, ok=True))
            linked["sp"].add(track.id)
            linked["yt"].add(twin.id)
    save()

    changed = {"sp": False, "yt": False}
    for source in ("sp", "yt"):
        target = OTHER[source]
        if not allowed_from(mode, source):
            continue
        for key in [k for k in failed if k.startswith(source + ":") and k[3:] not in present[source]]:
            del failed[key]                   # no longer in the playlist, nothing to report
        queue: list[tuple[str, dict]] = []

        def flush():
            if not queue:
                return
            batch = queue[:]
            queue.clear()                     # cleared first: a failed batch must never be sent twice
            sides[target].add(ids[target], list(dict.fromkeys(key for key, _ in batch)))
            done[f"added_{target}"] += len(batch)
            changed[target] = True
            links.extend(l for _, l in batch if l not in links)
            save()

        for link in readd[target]:
            link["ok"] = False
            queue.append((link[target], link))
        todo = [t for t in {t.id: t for t in fresh[source]}.values() if t.id not in linked[source]
                and now() - failed.get(f"{source}:{t.id}", {}).get("at", 0) > RETRY_NOT_FOUND]
        try:
            for n, track in enumerate(todo, 1):
                if stopped():
                    raise SyncError("stopped")
                emit("matching", side=target, n=n, total=len(todo), title=track.title, artist=track.artist)
                found = sides[target].find(track)
                key = f"{source}:{track.id}"
                if not found:
                    failed[key] = {"title": track.title, "artist": track.artist, "at": now()}
                    continue
                failed.pop(key, None)
                pair_ids = {source: track.id, target: found.id}
                link = _link(pair_ids["sp"], pair_ids["yt"], track, ok=found.id in present[target])
                linked[source].add(track.id)
                if found.id in present[target] or found.id in linked[target]:
                    links.append(link)        # already there, or another version of the same song
                    continue
                linked[target].add(found.id)
                queue.append((found.id, link))
                if len(queue) >= BATCH:
                    flush()
        finally:
            flush()                           # an outage must not throw away finished work

    # 4. Look again and confirm that the additions really arrived.
    if any(changed.values()):
        time.sleep(settle)
        for side in ("sp", "yt"):
            if not changed[side]:
                continue
            emit("checking", side=side)
            now_there = sides[side].read(ids[side])
            have = {t.id for t in now_there if t.id}
            used = {l[side] for l in links}
            spare = Index([t for t in now_there if t.id and t.id not in used])
            taken = set()
            for link in links:
                if link.get("ok"):
                    continue
                if link[side] in have:
                    link["ok"] = True
                elif link[OTHER[side]] in present[OTHER[side]]:
                    twin = spare.find(present[OTHER[side]][link[OTHER[side]]], taken)
                    if twin:
                        taken.add(id(twin))
                        link[side], link["ok"] = twin.id, True
    done["missing"] = len(failed)
    save()
    return done


def _link(sp: str, yt: str, track: Track, ok: bool) -> dict:
    return {"sp": sp, "yt": yt, "title": track.title, "artist": track.artist, "ok": ok, "gone": None, "tries": 0}
