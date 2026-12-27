// The same rules as playlist_sync/matching.py and playlist_sync/engine.py, for the browser.
// tests/test_web.py checks that both give the same results.
export class SyncError extends Error {
  constructor(code, info = {}) { super(code); this.code = code; this.info = info; }
}
export const track = (id, title, artists, duration = null, extra = {}) => ({id, title, artists, duration, ...extra});

const VERSIONS = "sped up|slowed|live|remix|acoustic|instrumental|karaoke|cover|nightcore|demo|extended|orchestral|unplugged|reprise|acapella|a cappella";
const L = "(?<![\\p{L}\\p{N}_])", R = "(?![\\p{L}\\p{N}_])";
const versionRe = () => new RegExp(`${L}(${VERSIONS})${R}`, "gu");
const isVersion = text => versionRe().test(text);
const SAME_WORD = {akusticka: "acoustic", akusticky: "acoustic", akustik: "acoustic", zive: "live", rmx: "remix",
  remixed: "remix", reverb: "slowed", instrumentalni: "instrumental"};
const NOISE = new RegExp(`${L}(remaster(ed)?|official|oficialni|video|videoclip|videoklip|audio|lyrics?|text|visuali[sz]er|feat|ft|featuring|prod|explicit|clean|deluxe|mono|stereo|hd|hq|4k|album version|single version|radio edit|original mix|bonus track|anniversary|edition|from|music video)${R}`, "u");
const BRACKETS = /[([{]([^)\]}]*)[)\]}]/gu;
const DASH = /\s+[-–—|]\s+/u;
const ARTIST_SPLIT = new RegExp(`\\s*(?:,|&|;|/|${L}feat${R}\\.?|${L}ft${R}\\.?|${L}featuring${R}|\\s[xX]\\s|\\s+and\\s+)\\s*`, "u");

const fold = text => (text || "").replaceAll("’", "'").normalize("NFKD").toLowerCase().replaceAll("ß", "ss").replace(/\p{M}/gu, "");
const own = (o, k) => Object.hasOwn(o, k) ? o[k] : k;
const words = text => fold(text).replace(/['`]/g, "").replaceAll("&", " and ").replace(/[^\p{L}\p{N}_]+/gu, " ")
  .split(" ").filter(Boolean).map(w => own(SAME_WORD, w)).join(" ");
const memo = (fn, store = new Map()) => key => {
  if (!store.has(key)) { if (store.size > 50000) store.clear(); store.set(key, fn(key)); }
  return store.get(key);
};
const cleanTitle = memo(title => {
  const text = fold(title).replace(BRACKETS, (_, inside) => NOISE.test(inside) && !isVersion(words(inside)) ? " " : ` ${inside} `);
  const [head, ...tail] = text.split(DASH);
  const kept = [head, ...tail.filter(p => isVersion(words(p)) || !NOISE.test(p))].join(" - ");
  return words(kept.replace(new RegExp(`\\s(feat|ft|featuring)${R}.*$`, "u"), "")) || words(title);
});
const versions = memo(title => [...new Set(words(title).match(versionRe()) || [])].sort().join());

function matched(a, b) {                          // difflib.SequenceMatcher: total size of matching blocks
  const where = new Map();
  [...b].forEach((c, j) => where.has(c) ? where.get(c).push(j) : where.set(c, [j]));
  const A = [...a];
  const go = (alo, ahi, blo, bhi) => {
    let bi = alo, bj = blo, size = 0, last = new Map();
    for (let i = alo; i < ahi; i++) {
      const now = new Map();
      for (const j of where.get(A[i]) || []) {
        if (j < blo) continue;
        if (j >= bhi) break;
        const k = (last.get(j - 1) || 0) + 1;
        now.set(j, k);
        if (k > size) { bi = i - k + 1; bj = j - k + 1; size = k; }
      }
      last = now;
    }
    return size ? size + go(alo, bi, blo, bj) + go(bi + size, ahi, bj + size, bhi) : 0;
  };
  return go(0, A.length, 0, [...b].length);
}
const plain = (a, b) => 2 * matched(a, b) / ([...a].length + [...b].length);
const byWord = s => s.split(" ").sort().join(" ");
const ratio = (a, b) => a === b ? 1 : !a || !b ? 0 : Math.max(plain(a, b), plain(byWord(a), byWord(b)));

function artistNames(t) {
  const out = [];
  for (const name of t.artists) for (let part of [name, ...name.split(ARTIST_SPLIT)]) {
    part = words(part).replace(/ topic$/, "").replace(/^the /, "");
    if (part && !out.includes(part)) out.push(part);
  }
  return out;
}
function readings(t) {
  const names = artistNames(t), out = [[cleanTitle(t.title), names]], cut = t.title.match(DASH);
  if (cut) {
    const left = t.title.slice(0, cut.index), right = t.title.slice(cut.index + cut[0].length);
    if (words(left)) out.push([cleanTitle(right), [...artistNames({artists: [left]}), ...names]]);
  }
  return out;
}
const latin = text => { const l = text.match(/\p{L}/gu) || []; return !l.length || l.filter(c => c < "\x80").length * 2 >= l.length; };
const numbers = text => [...new Set(text.match(/\p{Nd}+/gu) || [])].sort().join();

export function score(a, b) {
  if (versions(a.title) !== versions(b.title)) return 0;
  const gap = a.duration && b.duration ? Math.abs(a.duration - b.duration) : null;
  if (gap !== null && gap > 15) return 0;
  let best = 0;
  for (const [ta, na] of readings(a)) for (const [tb, nb] of readings(b)) {
    const title = ratio(ta, tb);
    if (title < 0.82 || numbers(ta) !== numbers(tb)) continue;
    const artist = Math.max(0, ...na.flatMap(x => nb.map(y => ratio(x, y))));
    if (artist < 0.75 && !(latin(na.join("")) !== latin(nb.join("")) && title >= 0.95 && gap !== null && gap <= 3)) continue;
    best = Math.max(best, 0.5 * title + 0.3 * artist + 0.2 * (gap === null ? 0.6 : 1 - gap / 15));
  }
  if (best && Math.max(0, ...artistNames(a).flatMap(x => artistNames(b).map(y => ratio(x, y)))) < 0.75) best *= 0.85;
  return best;
}
export function bestMatch(t, candidates) {
  let top = 0, hit = null;
  for (const c of candidates) if (c.id) { const s = score(t, c); if (s > top) { top = s; hit = c; } }
  return hit;
}
class Index {
  constructor(tracks) {
    this.buckets = new Map();
    for (const t of tracks) for (const k of this.keys(t)) this.buckets.has(k) ? this.buckets.get(k).push(t) : this.buckets.set(k, [t]);
  }
  keys(t) { return new Set(readings(t).flatMap(([title, names]) => ["t:" + title, ...names.map(n => "a:" + n)])); }
  find(t, taken) {
    let top = 0, hit = null;
    const seen = new Set();
    for (const k of this.keys(t)) for (const other of this.buckets.get(k) || []) {
      if (seen.has(other) || taken.has(other)) continue;
      seen.add(other);
      const s = score(t, other);
      if (s > top) { top = s; hit = other; }
    }
    return hit;
  }
}
export function searchText(t) {
  const title = t.title.replace(BRACKETS, (all, inside) => NOISE.test(fold(inside)) && !isVersion(words(inside)) ? "" : all);
  const [head, ...tail] = title.split(DASH);
  const text = [head, ...tail.filter(p => isVersion(words(p)) || !NOISE.test(fold(p)))].join(" - ")
    .replace(new RegExp(`\\s(feat|ft|featuring)${R}.*$`, "iu"), "").trim() || t.title;
  return [text, (t.artists[0] || "").replace(/ - Topic$/, "")];
}

const WEEK = 7 * 24 * 3600, OTHER = {sp: "yt", yt: "sp"};
export const emptyState = () => ({links: [], failed: {}});
const allowedFrom = (mode, side) => mode === "both" || mode === `${side}2${OTHER[side]}`;
const newLink = (sp, yt, t, ok) => ({sp, yt, title: t.title, artist: t.artists.join(", "), ok, gone: null, tries: 0});

export async function syncPair(pair, state, sides, {emit = () => {}, save = () => {}, stopped = () => false,
    allowMass = false, now = () => Date.now() / 1000, settle = 4000} = {}) {
  const failed = state.failed, done = {added_sp: 0, added_yt: 0, removed_sp: 0, removed_yt: 0, missing: 0};
  const ids = {sp: pair.sp, yt: pair.yt}, mode = pair.mode, both = ["sp", "yt"], lists = {}, present = {};
  for (const s of both) {
    emit("reading", {side: s});
    lists[s] = await sides[s].read(ids[s]);
    present[s] = new Map(lists[s].filter(t => t.id).map(t => [t.id, t]));
  }
  // 1. Compare what we remember with what is there now.
  let keep = [], taken = new Set(), index = {};
  const vanished = [], readd = {sp: [], yt: []};
  for (const s of both) {
    const used = new Set(state.links.map(l => l[s]));
    index[s] = new Index(lists[s].filter(t => !t.id || !used.has(t.id)));
  }
  for (const link of state.links) {
    const here = {sp: present.sp.has(link.sp), yt: present.yt.has(link.yt)};
    if (!here.sp && !here.yt) continue;
    if (here.sp && here.yt) { link.ok = true; link.gone = null; keep.push(link); continue; }
    const side = here.sp ? "yt" : "sp", o = OTHER[side];
    const twin = index[side].find(present[o].get(link[o]), taken);
    if (twin) {
      taken.add(twin);
      if (twin.id) { link[side] = twin.id; link.ok = true; link.gone = null; }
      keep.push(link);
    } else if (link.gone) keep.push(link);
    else if (!link.ok) {
      link.tries = (link.tries || 0) + 1;
      if (link.tries > 1) failed[`${o}:${link[o]}`] = {title: link.title, artist: link.artist, at: now()};
      else { readd[side].push(link); keep.push(link); }
    } else { vanished.push([side, link]); keep.push(link); }
  }
  for (const s of both) {
    const count = vanished.filter(v => v[0] === s).length, total = state.links.filter(l => l.ok && !l.gone).length;
    if (!allowMass && count && ((count >= 10 && count > total * 0.25) || (count >= 3 && count === total)))
      throw new SyncError("brake", {side: s, count, total});
  }
  // 2. Removals, only where the direction and the setting allow it.
  const remove = {sp: [], yt: []};
  for (const [s, link] of vanished) {
    if (!allowedFrom(mode, s)) readd[s].push(link);
    else if (pair.deletes) remove[OTHER[s]].push(link);
    else link.gone = s;
  }
  for (const s of both) {
    const dropped = new Set(remove[s]), left = keep.filter(l => !dropped.has(l)), used = new Set(left.map(l => l[s]));
    const targets = new Set(remove[s].map(l => l[s]).filter(id => !used.has(id)));
    if (targets.size) {
      emit("removing", {side: s, count: targets.size});
      await sides[s].remove(ids[s], lists[s].filter(t => targets.has(t.id)));
      done["removed_" + s] += targets.size;
      targets.forEach(id => present[s].delete(id));
    }
    keep = left;
  }
  state.links = keep;
  save();
  // 3. New tracks. First pair up what both playlists already have.
  const linked = {}, fresh = {};
  for (const s of both) {
    linked[s] = new Set(state.links.map(l => l[s]));
    fresh[s] = lists[s].filter(t => !t.dead && present[s].has(t.id) && !linked[s].has(t.id));
  }
  const known = new Index(fresh.yt);
  taken = new Set();
  for (const t of fresh.sp) {
    const twin = known.find(t, taken);
    if (twin && !linked.yt.has(twin.id) && !linked.sp.has(t.id)) {
      taken.add(twin);
      state.links.push(newLink(t.id, twin.id, t, true));
      linked.sp.add(t.id); linked.yt.add(twin.id);
    }
  }
  save();
  const changed = {sp: false, yt: false};
  for (const source of both) {
    const target = OTHER[source];
    if (!allowedFrom(mode, source)) continue;
    for (const k of Object.keys(failed)) if (k.startsWith(source + ":") && !present[source].has(k.slice(3))) delete failed[k];
    let queue = [];
    const flush = async () => {
      if (!queue.length) return;
      const batch = queue;
      queue = [];
      await sides[target].add(ids[target], [...new Set(batch.map(b => b[0]))]);
      done["added_" + target] += batch.length;
      changed[target] = true;
      for (const [, l] of batch) if (!state.links.includes(l)) state.links.push(l);
      save();
    };
    const size = sides[target].batch || 25;
    try {
      for (const l of readd[target]) { l.ok = false; queue.push([l[target], l]); if (queue.length >= size) await flush(); }
      const todo = [...new Map(fresh[source].map(t => [t.id, t])).values()].filter(t => !linked[source].has(t.id)
        && now() - (failed[`${source}:${t.id}`]?.at || 0) > WEEK);
      for (const [n, t] of todo.entries()) {
        if (stopped()) throw new SyncError("stopped");
        emit("matching", {side: target, n: n + 1, total: todo.length, title: t.title, artist: t.artists.join(", ")});
        const found = await sides[target].find(t), key = `${source}:${t.id}`;
        if (!found) { failed[key] = {title: t.title, artist: t.artists.join(", "), at: now()}; continue; }
        delete failed[key];
        const there = present[target].has(found.id), pairIds = {[source]: t.id, [target]: found.id};
        const link = newLink(pairIds.sp, pairIds.yt, t, there);
        linked[source].add(t.id);
        if (there || linked[target].has(found.id)) { state.links.push(link); continue; }
        linked[target].add(found.id);
        queue.push([found.id, link]);
        if (queue.length >= size) await flush();
      }
    } finally { await flush(); }
  }
  // 4. Look again and confirm that the additions really arrived.
  if (changed.sp || changed.yt) {
    await new Promise(r => setTimeout(r, settle));
    for (const s of both) if (changed[s]) {
      emit("checking", {side: s});
      const there = await sides[s].read(ids[s]), have = new Set(there.map(t => t.id)), used = new Set(state.links.map(l => l[s]));
      const spare = new Index(there.filter(t => t.id && !t.dead && !used.has(t.id))), o = OTHER[s];
      taken = new Set();
      for (const l of state.links) {
        if (l.ok) continue;
        if (have.has(l[s])) l.ok = true;
        else if (present[o].has(l[o])) {
          const twin = spare.find(present[o].get(l[o]), taken);
          if (twin) { taken.add(twin); l[s] = twin.id; l.ok = true; }
        }
      }
    }
  }
  done.missing = Object.keys(failed).length;
  save();
  return done;
}
