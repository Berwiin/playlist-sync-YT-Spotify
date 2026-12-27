// The web version has no server. This file answers the calls that the window sends in the desktop program,
// talks to Spotify and YouTube straight from the browser and keeps everything in this browser's storage.
import {SyncError, bestMatch, emptyState, searchText, syncPair, track} from "./core.js";

const VERSION = "0.3.0";
const HERE = location.origin + location.pathname.replace(/index\.html$/, "");
const SP_SCOPE = "playlist-read-private playlist-read-collaborative playlist-modify-private playlist-modify-public";
const YT_SCOPE = "https://www.googleapis.com/auth/youtube";
const get = (k, other = null, box = localStorage) => { try { return JSON.parse(box.getItem("ps." + k)) ?? other; } catch { return other; } };
const put = (k, v, box = localStorage) => v == null ? box.removeItem("ps." + k) : box.setItem("ps." + k, JSON.stringify(v));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const seconds = () => Date.now() / 1000;
const random = () => btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(48)))).replace(/\+/g, "-").replace(/\//g, "_");
const leaving = () => new Promise(() => {});       // the page is about to change, so nothing should continue

async function request(service, method, url, token, body) {
  for (let i = 0; ; i++) {
    let r;
    try {
      r = await fetch(url, {method, headers: {Authorization: "Bearer " + await token(), ...(body && {"Content-Type": "application/json"})},
        body: body && JSON.stringify(body)});
    } catch (e) {
      if (e instanceof SyncError) throw e;
      if (method !== "GET" || i > 2) throw new SyncError("offline", {service});  // a repeated write could add a song twice
      await sleep(1000 * 2 ** i);
      continue;
    }
    if (r.status >= 500 && method === "GET" && i < 4) { await sleep(1000 * 2 ** i); continue; }
    return r;
  }
}
const parsed = async r => { const text = await r.text(); try { return text ? JSON.parse(text) : {}; } catch { return {}; } };

// Spotify: official Web API with the user's own Client ID and PKCE
async function spotifyLogin(clientId) {
  clientId = (clientId || "").trim();
  if (!/^[0-9a-f]{32}$/.test(clientId)) throw new SyncError("bad_client_id");
  const verifier = random(), state = random();
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  const challenge = btoa(String.fromCharCode(...hash)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=/g, "");
  put("sp_login", {clientId, verifier, state}, sessionStorage);
  location.assign("https://accounts.spotify.com/authorize?" + new URLSearchParams({client_id: clientId, response_type: "code",
    redirect_uri: HERE, state, scope: SP_SCOPE, code_challenge_method: "S256", code_challenge: challenge, show_dialog: "true"}));
  return leaving();
}
async function spotifyToken(form, old) {
  let r;
  try { r = await fetch("https://accounts.spotify.com/api/token", {method: "POST", body: new URLSearchParams(form)}); }
  catch { throw new SyncError("offline", {service: "spotify"}); }
  if (r.status === 400 || r.status === 401) throw new SyncError("need_login", {service: "spotify"});
  if (!r.ok) throw new SyncError("service", {service: "spotify", status: r.status});
  const d = await r.json();
  const token = {client_id: form.client_id, access: d.access_token, until: seconds() + d.expires_in - 60, refresh: d.refresh_token || old};
  put("spotify", token);
  return token;
}
const spotifyAccess = (rejected = "") => navigator.locks.request("ps.token", async () => {   // the refresh token rotates: one tab at a time
  const t = get("spotify");
  if (!t) throw new SyncError("need_login", {service: "spotify"});
  if (t.until > seconds() && t.access !== rejected) return t.access;
  return (await spotifyToken({grant_type: "refresh_token", refresh_token: t.refresh, client_id: t.client_id}, t.refresh)).access;
});
const spotify = {
  async call(method, path, body) {
    let rejected = "", last = "";
    for (let i = 0; i < 6; i++) {
      const r = await request("spotify", method, "https://api.spotify.com/v1" + path, async () => last = await spotifyAccess(rejected), body);
      if (r.status === 401) {
        if (rejected) throw new SyncError("need_login", {service: "spotify"});
        rejected = last;
        continue;
      }
      if (r.status === 429) {
        const wait = +(r.headers.get("Retry-After") || 5 * (i + 1));
        if (wait > 60 || /quota/i.test(await r.text())) break;
        await sleep(1000 * wait + 1000);
        continue;
      }
      if (r.status === 403) throw new SyncError("spotify_403");
      if (r.status === 404) throw new SyncError("playlist_gone", {service: "spotify"});
      if (!r.ok) throw new SyncError("service", {service: "spotify", status: r.status});
      return parsed(r);
    }
    throw new SyncError("rate_limited", {service: "spotify"});
  },
  async pages(path) {
    const out = [];
    for (let offset = 0; ; offset += 50) {
      const page = await this.call("GET", `${path}?limit=50&offset=${offset}`);
      out.push(...page.items);
      if (!page.next) return out;
    }
  },
  async me() { const d = await this.call("GET", "/me"); return {id: d.id, name: d.display_name || d.id}; },
  async playlists() {
    const me = (await this.me()).id;
    return (await this.pages("/me/playlists")).filter(p => p && (p.owner.id === me || p.collaborative))
      .map(p => ({id: p.id, name: p.name, count: (p.items || p.tracks)?.total}));
  },
  async create(name) { return (await this.call("POST", "/me/playlists", {name, public: false})).id; },
  track: t => track(t.id, t.name || "", (t.artists || []).map(a => a.name).filter(Boolean), Math.round((t.duration_ms || 0) / 1000) || null),
  async read(id) {
    return (await this.pages(`/playlists/${id}/items`)).filter(r => !r.is_local).map(r => r.item || r.track)
      .filter(t => t && (t.type || "track") === "track").map(this.track);
  },
  async find(t) {
    const [title, artist] = searchText(t), queries = [`track:"${title}" artist:"${artist}"`, `${title} ${artist}`];
    if (title.includes(" - ")) queries.push(title);
    for (const q of queries) {
      const page = await this.call("GET", "/search?" + new URLSearchParams({q: q.slice(0, 240), type: "track", limit: 10}));
      const hit = bestMatch(t, page.tracks.items.filter(Boolean).map(this.track));
      if (hit) return hit;
    }
    return null;
  },
  async add(id, ids) {
    for (let i = 0; i < ids.length; i += 50) await this.call("POST", `/playlists/${id}/items`, {uris: ids.slice(i, i + 50).map(x => "spotify:track:" + x)});
  },
  async remove(id, tracks) {
    const ids = [...new Set(tracks.map(t => t.id))];
    for (let i = 0; i < ids.length; i += 50) await this.call("DELETE", `/playlists/${id}/items`, {items: ids.slice(i, i + 50).map(x => ({uri: "spotify:track:" + x}))});
  },
};

// YouTube: official Data API with the user's own Google client. Its playlists are the ones in YouTube Music.
function googleLogin(clientId, {silent = false, then = null} = {}) {
  clientId = (clientId || "").trim();
  if (!/^[\w-]+\.apps\.googleusercontent\.com$/.test(clientId)) throw new SyncError("bad_google_id");
  const state = random();
  put("yt_login", {clientId, state, silent, then}, sessionStorage);
  location.assign("https://accounts.google.com/o/oauth2/v2/auth?" + new URLSearchParams({client_id: clientId, redirect_uri: HERE,
    response_type: "token", scope: YT_SCOPE, state, prompt: silent ? "none" : "select_account"}));
  return leaving();
}
const googleReady = () => (get("google", null, sessionStorage)?.until || 0) > seconds();
const youtube = {
  batch: 1,                                         // every added song costs quota, so each one is remembered at once
  async call(method, path, params, body) {
    for (let i = 0; ; i++) {
      const r = await request("youtube", method, `https://www.googleapis.com/youtube/v3/${path}?` + new URLSearchParams(params), async () => {
        if (!googleReady()) throw new SyncError("need_login", {service: "youtube"});
        return get("google", null, sessionStorage).access;
      }, body);
      if (r.ok) return parsed(r);
      const reason = (await parsed(r)).error?.errors?.[0]?.reason || "";
      if (r.status === 401) { put("google", null, sessionStorage); throw new SyncError("need_login", {service: "youtube"}); }
      if (/quotaExceeded|dailyLimit/i.test(reason)) throw new SyncError("yt_quota");
      if ((r.status === 429 || /rateLimit/i.test(reason) || r.status === 409) && i < 3) { await sleep(3000 * (i + 1)); continue; }
      if (r.status === 429 || /rateLimit/i.test(reason)) throw new SyncError("rate_limited", {service: "youtube"});
      if (/accessNotConfigured|SERVICE_DISABLED/i.test(reason)) throw new SyncError("yt_api_off");
      if (/insufficientPermissions/i.test(reason)) throw new SyncError("yt_scope");
      if (r.status === 404) throw new SyncError("playlist_gone", {service: "youtube"});
      throw new SyncError("service", {service: "youtube", status: reason || r.status});
    }
  },
  async pages(path, params) {
    const out = [];
    for (let pageToken = ""; ;) {
      const page = await this.call("GET", path, {...params, maxResults: 50, ...(pageToken && {pageToken})});
      out.push(...(page.items || []));
      if (!(pageToken = page.nextPageToken)) return out;
    }
  },
  async me() {
    const c = (await this.call("GET", "channels", {part: "snippet", mine: true})).items?.[0];
    if (!c) throw new SyncError("yt_no_channel");
    return {id: c.id, name: c.snippet.title};
  },
  async playlists() {
    return (await this.pages("playlists", {part: "snippet,contentDetails", mine: true}))
      .map(p => ({id: p.id, name: p.snippet.title, count: p.contentDetails?.itemCount}));
  },
  async create(name) {
    return (await this.call("POST", "playlists", {part: "snippet,status"}, {snippet: {title: name}, status: {privacyStatus: "private"}})).id;
  },
  async details(ids) {
    const out = new Map();
    ids = [...new Set(ids)];
    for (let i = 0; i < ids.length; i += 50) {
      const page = await this.call("GET", "videos", {part: "snippet,contentDetails", id: ids.slice(i, i + 50).join(), maxResults: 50});
      for (const v of page.items || []) {
        const d = (v.contentDetails?.duration || "").match(/^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$/) || [];
        const time = (+d[1] || 0) * 86400 + (+d[2] || 0) * 3600 + (+d[3] || 0) * 60 + (+d[4] || 0);
        out.set(v.id, track(v.id, v.snippet.title, [v.snippet.channelTitle.replace(/\s*(VEVO|Official)$/i, "")], time || null));
      }
    }
    return out;
  },
  async read(id) {
    const rows = await this.pages("playlistItems", {part: "snippet", playlistId: id});
    const known = await this.details(rows.map(r => r.snippet.resourceId.videoId));
    // A deleted video keeps its place, so it is neither a new song nor a removal.
    return rows.map(r => ({...(known.get(r.snippet.resourceId.videoId) || track(r.snippet.resourceId.videoId, r.snippet.title, [], null, {dead: true})), row: r.id}));
  },
  async find(t) {
    const [title, artist] = searchText(t);
    const page = await this.call("GET", "search", {part: "snippet", type: "video", videoCategoryId: 10, maxResults: 15, q: `${artist} ${title}`.trim()});
    const ids = (page.items || []).map(i => i.id.videoId), known = await this.details(ids);
    return bestMatch(t, ids.map(i => known.get(i)).filter(Boolean));
  },
  async add(id, ids) {
    for (const videoId of ids) await this.call("POST", "playlistItems", {part: "snippet"}, {snippet: {playlistId: id, resourceId: {kind: "youtube#video", videoId}}});
  },
  async remove(id, tracks) { for (const t of tracks) await this.call("DELETE", "playlistItems", {id: t.row}); },
};

// The clock and the calls of the window
let running = null, progress = {}, stop = false, spError = null, ytError = null;
const settings = () => ({auto: true, hours: 12, autostart: false, lang: null, ...get("settings", {})});
const pairs = () => get("pairs", []);
const times = () => ({tried: 0, ok: 0, ...get("times", {})});
function next() {
  const s = settings(), t = times();
  if (!s.auto || !pairs().some(p => p.on !== false)) return null;
  return t.tried ? t.tried + (t.retry ? 1800 : s.hours * 3600) : seconds();
}
async function start(only = null, allowMass = false) {
  if (running) return {started: false};
  const google = get("accounts", {}).youtube;
  if (google && !googleReady()) {                   // the Google sign in lasts an hour, this renews it without a question
    if (!only) put("times", {...times(), tried: seconds()});
    return googleLogin(google.client_id, {silent: true, then: {only, allowMass}});
  }
  stop = false;
  navigator.locks.request("ps.sync", {ifAvailable: true}, lock => lock && run(only, allowMass));
  await sleep(30);
  return {started: true};
}
async function run(only, allowMass) {
  const chosen = pairs().filter(p => only ? p.id === only : p.on !== false);
  let good = true, retry = false, shared = null;
  if (!only) put("times", {...times(), tried: seconds()});
  try {
    for (const p of chosen) {
      running = p.id; progress = {step: "connecting"};
      const state = get("state." + p.id) || emptyState();
      let last;
      try {
        if (shared) throw shared;
        const done = await syncPair(p, state, {sp: spotify, yt: youtube}, {allowMass, stopped: () => stop,
          emit: (step, info) => progress = {step, ...info}, save: () => { if (pairs().some(x => x.id === p.id)) put("state." + p.id, state); }});
        last = {done};
      } catch (e) {
        good = false;
        const code = e instanceof SyncError ? e.code : "unexpected";
        last = {error: {code, ...(e.info || {detail: e.name})}};
        retry ||= ["offline", "service"].includes(code);
        if (["need_login", "rate_limited", "yt_quota", "yt_api_off", "yt_scope", "offline", "stopped"].includes(code)) shared = e;
      }
      if (pairs().some(x => x.id === p.id)) put("last." + p.id, {at: seconds(), ...last});
    }
    if (!only) put("times", {...times(), retry, ...(good && {ok: seconds()})});
  } finally { running = null; progress = {}; }
}
function view() {
  const states = Object.fromEntries(pairs().map(p => [p.id, get("state." + p.id) || emptyState()]));
  return {web: true, version: VERSION, settings: settings(), accounts: get("accounts", {}), last_ok: times().ok, running, progress, next: next(),
    yt_login: {busy: false, error: ytError}, sp_error: spError, redirect: HERE, free: false, cloud: false, damaged: false,
    pairs: pairs().map(p => ({...p, last: get("last." + p.id), linked: states[p.id].links.length,
      failed: Object.entries(states[p.id].failed).map(([k, f]) => ({title: f.title, artist: f.artist, side: k.slice(0, 2)}))
        .sort((a, b) => a.title.localeCompare(b.title))}))};
}
async function savePair(b) {
  const all = pairs(), old = all.find(p => p.id === b.id);
  if (!["both", "sp2yt", "yt2sp"].includes(b.mode)) throw new SyncError("bad_request");
  if (old) { Object.assign(old, {mode: b.mode, deletes: !!b.deletes, on: b.on !== false}); return put("pairs", all); }
  let {sp, yt, sp_name, yt_name} = b;
  if (!sp && !yt) throw new SyncError("pick_playlist");
  if (all.some(p => (sp && p.sp === sp) || (yt && p.yt === yt))) throw new SyncError("pair_exists");
  if (!sp) sp = await spotify.create(sp_name = yt_name);
  if (!yt) yt = await youtube.create(yt_name = sp_name);
  put("pairs", [...pairs(), {id: random().slice(0, 8), sp, yt, sp_name, yt_name, mode: b.mode, deletes: !!b.deletes, on: true}]);
}
const account = (name, value) => { const a = get("accounts", {}); if (value) a[name] = value; else delete a[name]; put("accounts", a); };
const actions = {
  "/api/state": view,
  "/api/playlists": async () => {
    if (!googleReady()) return googleLogin(get("accounts", {}).youtube.client_id, {silent: true});
    const [sp, yt] = await Promise.all([spotify.playlists(), youtube.playlists()]);
    return {sp, yt};
  },
  "/api/settings": b => put("settings", {...settings(), ...b}),
  "/api/spotify/login": b => spotifyLogin(b.client_id),
  "/api/spotify/logout": () => { put("spotify", null); account("spotify"); },
  "/api/youtube/login": b => googleLogin(b.client_id || get("accounts", {}).youtube?.client_id),
  "/api/youtube/logout": () => { put("google", null, sessionStorage); account("youtube"); },
  "/api/pairs/save": savePair,
  "/api/pairs/delete": b => { put("pairs", pairs().filter(p => p.id !== b.id)); put("state." + b.id, null); put("last." + b.id, null); },
  "/api/sync": b => start(b.pair, b.allow === true),
  "/api/stop": () => { stop = true; },
};
window.BACKEND = async (path, body) => {
  await arrived;
  try { return await actions[path](body || {}) || {}; }
  catch (e) { return {error: e instanceof SyncError ? {code: e.code, ...e.info} : {code: "unexpected", detail: e.name}}; }
};

// Coming back from a sign in page
const arrived = (async () => {
  const query = new URLSearchParams(location.search), hash = new URLSearchParams(location.hash.slice(1));
  const sp = get("sp_login", null, sessionStorage), yt = get("yt_login", null, sessionStorage);
  if (query.has("state") || hash.has("state")) history.replaceState(null, "", HERE);    // no token stays in the address bar
  if (sp && query.get("state") === sp.state) {
    put("sp_login", null, sessionStorage);
    try {
      if (!query.get("code")) throw new SyncError("login_cancelled");
      await spotifyToken({grant_type: "authorization_code", code: query.get("code"), redirect_uri: HERE, client_id: sp.clientId, code_verifier: sp.verifier});
      account("spotify", {...await spotify.me(), client_id: sp.clientId, since: seconds()});
    } catch (e) { spError = e instanceof SyncError ? {code: e.code, ...e.info} : {code: "unexpected", detail: e.name}; }
  }
  if (yt && (hash.get("state") || query.get("state")) === yt.state) {
    put("yt_login", null, sessionStorage);
    try {
      if (!hash.get("access_token")) throw new SyncError(yt.silent ? "need_login" : "login_cancelled", {service: "youtube"});
      put("google", {access: hash.get("access_token"), until: seconds() + +hash.get("expires_in") - 60}, sessionStorage);
      const me = await youtube.me(), before = get("accounts", {}).youtube;
      if (yt.silent && before && before.id !== me.id) { put("google", null, sessionStorage); throw new SyncError("need_login", {service: "youtube"}); }
      account("youtube", {...me, client_id: yt.clientId});
      if (yt.then) setTimeout(() => start(yt.then.only, yt.then.allowMass));
    } catch (e) { ytError = e instanceof SyncError ? {code: e.code, ...e.info} : {code: "unexpected", detail: e.name}; }
  }
})();
const typing = () => /INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || "") && document.activeElement.type !== "checkbox";
arrived.then(() => setInterval(() => {
  const a = get("accounts", {}), due = next();
  if (a.spotify && a.youtube && due !== null && seconds() >= due && !running && !typing()) start();
}, 5000));
addEventListener("beforeunload", e => { if (running) e.preventDefault(); });
