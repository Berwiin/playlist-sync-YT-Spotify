import {readFileSync, writeFileSync, mkdtempSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {pathToFileURL} from "node:url";
const copy = join(mkdtempSync(join(tmpdir(), "ps")), "core.mjs");
writeFileSync(copy, readFileSync(new URL("../docs/core.js", import.meta.url)));
const {score, searchText, syncPair, emptyState, track, SyncError} = await import(pathToFileURL(copy));
const data = JSON.parse(readFileSync(0, "utf8")), out = {};
if (data.pairs) {
  out.scores = data.pairs.map(([a, b]) => score(data.tracks[a], data.tracks[b]));
  out.search = data.tracks.map(searchText);
}
class Fake {
  constructor(side, n, missing) {
    this.items = [];
    this.catalogue = new Map([...Array(n).keys()].filter(i => !missing.includes(i)).map(i => [i, track(side + i, `Song number ${i}`, [`Artist ${i}`], 100 + i)]));
  }
  async read() { return this.items.map(n => this.catalogue.get(n)); }
  async find(t) { return this.catalogue.get(+t.title.split(" ").at(-1)) || null; }
  async add(_, ids) { this.items.push(...ids.map(i => +i.slice(2))); }
  async remove(_, tracks) { const gone = new Set(tracks.map(t => t.id)); this.items = this.items.filter(n => !gone.has(this.catalogue.get(n).id)); }
}
if (data.games) {
  out.games = [];
  for (const g of data.games) {
    const sp = new Fake("sp", g.n, []), yt = new Fake("yt", g.n, g.missing), state = emptyState(), results = [];
    for (const [r, round] of g.rounds.entries()) {
      sp.items = [...round.sp]; yt.items = [...round.yt];
      let done;
      try { done = await syncPair(round.pair, state, {sp, yt}, {settle: 0, allowMass: round.allow, now: () => 1e6 * (r + 1)}); }
      catch (e) { if (!(e instanceof SyncError)) throw e; done = {code: e.code, ...e.info}; }
      results.push({done, sp: [...sp.items], yt: [...yt.items]});
    }
    out.games.push(results);
  }
}
process.stdout.write(JSON.stringify(out));
