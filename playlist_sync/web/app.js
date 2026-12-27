"use strict";
const TEXT = {
cs: {
 next: "Příští synchronizace {t}", soon: "Synchronizace začne za chvilku", off: "Automatika je vypnutá", setup: "Připoj oba účty a vyber playlisty", nopair: "Vyber, které playlisty k sobě patří", working: "Právě synchronizuji",
 lastok: "Naposledy v pořádku {t}.", never: "Ještě neproběhla žádná synchronizace.", now: "Synchronizovat teď", stop: "Zastavit",
 connect: "Připojit", disconnect: "Odpojit účet", connected: "Připojený účet", again: "Přihlásit znovu",
 sp1: "Otevři", sp2: "a vytvoř aplikaci (Create app). Název si zvol libovolný, zaškrtni Web API.", sp3: "Do Redirect URIs vlož přesně:", sp4: "Zkopíruj Client ID a vlož ho sem:",
 spwhy: "Spotify povoluje jedné takové aplikaci jen pár lidí, proto si každý zakládá svoji. Je zdarma, ale tvůj účet musí mít Premium.", clientid: "Client ID, 32 znaků",
 spage: "Spotify chce přihlášení obnovit každých 6 měsíců, tady do {t}.",
 prem: "S Premium", premd: "(oběma směry, i soukromé playlisty, bez omezení délky)", free: "Bez Premium", freed: "(jen ze Spotify do YouTube Music, jen veřejné playlisty, jen prvních 100 skladeb)",
 free1: "Ke Spotify se nepřihlašuješ a nic nezakládáš. U každé dvojice jen vložíš odkaz na svůj veřejný playlist.", freeon: "Pokračovat bez Premium", freewho: "Bez Premium, přes veřejné odkazy", toprem: "Přejít na Premium",
 freetip: "Chceš oba směry i bez vlastního Premium? Spotify dovoluje, aby ti Client ID půjčil někdo, kdo Premium má. V User Management své aplikace tě přidá podle mailu (nejvýš 5 lidí) a ty zvolíš možnost S Premium.",
 splink: "Odkaz na veřejný playlist", splinkh: "Ve Spotify: Sdílet, Kopírovat odkaz na playlist. Musí být veřejný.", freeonly: "Tenhle směr potřebuje Premium", free100: "Bez Premium vidím jen prvních 100 skladeb. Co je v playlistu dál, se nepřenese.",
 e_bad_link: "Tohle není odkaz na playlist. Má vypadat jako open.spotify.com/playlist/ a za tím 22 znaků.", e_not_public: "Playlist nejde otevřít. Zkontroluj odkaz a nastav ho ve Spotify jako veřejný.", e_spotify_changed: "Spotify změnilo svoji stránku a program ji neumí přečíst. Stáhni novější verzi, nebo použij možnost S Premium.", e_needs_premium: "Na tohle je potřeba možnost S Premium.",
 ytwhy: "Otevře se samostatné okno prohlížeče. Přihlas se v něm ke Google účtu, který používáš v YouTube Music, a okno se samo zavře.", ytwait: "Čekám na přihlášení v otevřeném okně", cancel: "Zrušit",
 ytalt: "Okno nefunguje? Vložit hlavičky ručně", ytaltd: "Na music.youtube.com otevři v prohlížeči nástroje pro vývojáře (F12), záložku Síť, klikni na libovolný požadavek browse a zkopíruj celé hlavičky požadavku.", paste: "Použít hlavičky",
 pairs: "Propojené playlisty", add: "Přidat dvojici", newlist: "Vytvořit nový se stejným názvem", choose: "Vyber playlist", save: "Propojit", loading: "Načítám playlisty z obou služeb",
 empty: "Zatím nic. Přidej první dvojici playlistů a synchronizace se rozběhne sama.", both: "Oběma směry", sp2yt: "Jen ze Spotify do YouTube Music", yt2sp: "Jen z YouTube Music do Spotify",
 deletes: "Přenášet i mazání", active: "Zapnuto", remove: "Zrušit propojení", surerem: "Opravdu zrušit propojení? Skladby v obou playlistech zůstanou.", linked: "Spárováno {n}",
 lost: "Nenalezené skladby ({n})", lostd: "Na druhé službě jsem nenašel stejnou nahrávku. Zkusím to znovu za týden.", onsp: "je na Spotify", onyt: "je na YouTube Music",
 result: "{t}: přidáno {a}, odebráno {r}.", nochange: "{t}: beze změn.",
 settings: "Nastavení", auto: "Synchronizovat automaticky", every: "Jak často", h6: "4krát denně", h12: "2krát denně", h24: "1krát denně", autostart: "Spouštět po přihlášení k počítači (na pozadí)",
 bg: "Okno můžeš zavřít, program poběží dál na pozadí. Když byl počítač vypnutý, zmeškanou synchronizaci dožene.", quit: "Úplně ukončit", quitted: "Program je ukončený. Okno můžeš zavřít.", gone: "Program neběží. Spusť ho znovu.",
 cloud: "Běh na GitHubu místo počítače", cloudd: "Synchronizace pak běží i s vypnutým počítačem. Vygeneruj tajný text a ulož ho ve svém repozitáři jako secret se jménem SYNC_CONFIG. Postup je v README.",
 cloudw: "Text obsahuje přihlášení k oběma účtům, u Googlu k celému účtu. Patří jen do Secrets, nikdy do souboru ani zprávy.", cloudb: "Vygenerovat text pro GitHub", copy: "Zkopírovat tajný text", copied: "Zkopírováno. Po uložení na GitHub vypni automatiku tady, ať neběží dvakrát.",
 s_connecting: "Připojuji se", s_reading: "Čtu playlist: {side}", s_matching: "Hledám na {side}: {artist}, {title} ({n} z {total})", s_removing: "Odebírám z {side}: {count}", s_checking: "Kontroluji {side}",
 e_need_login: "{service}: přihlášení vypršelo. Přihlas se znovu nahoře.", e_rate_limited: "{service} hlásí moc dotazů najednou. Hotová práce je uložená, zbytek se dodělá později.", e_offline: "{service} není dostupné. Zkontroluj internet.",
 e_service: "{service} vrátilo chybu ({status}). Zkusím to znovu.", e_brake: "Na {side} najednou zmizelo {count} z {total} skladeb. Pro jistotu jsem nic nezměnil. Smazal jsi je opravdu ty?", brakeok: "Ano, pokračovat",
 e_playlist_gone: "Playlist na {service} už neexistuje. Zruš propojení a vytvoř nové.", e_spotify_403: "Spotify odmítlo přístup. Zkontroluj, že má účet Premium a že playlist patří tobě.", e_youtube_changed: "YouTube Music vrátilo něco nečekaného. Pokud to trvá, stáhni novější verzi programu.",
 e_not_owner: "Playlist na {service} není tvůj, takže z něj nejde mazat.", e_login_cancelled: "Přihlášení nebylo dokončené.", e_no_browser: "Nenašel jsem Chrome, Edge ani Brave. Použij ruční vložení hlaviček.", e_bad_client_id: "Client ID má 32 znaků, jen číslice a písmena a až f.",
 e_bad_headers: "V textu chybí cookie z YouTube Music. Zkopíruj celé hlavičky požadavku.", e_other_account: "Přihlásil ses jiným Spotify účtem než tady v programu.", e_pick_playlist: "Vyber playlist aspoň na jedné straně.", e_pair_exists: "Jeden z playlistů už je propojený.",
 e_autostart_blocked: "Správce počítače nedovoluje spouštění po přihlášení.", e_stopped: "Zastaveno. Hotová práce je uložená.", e_unexpected: "Nečekaná chyba ({detail}).", e_bad_request: "Tohle se nepovedlo. Spusť program znovu.",
 webbg: "Webová verze pracuje, jen když je tahle stránka otevřená. Zmeškanou synchronizaci dožene, jakmile stránku znovu otevřeš. Všechno zůstává v tomhle prohlížeči.", webprog: "Chceš synchronizaci na pozadí, nebo bez Spotify Premium? Stáhni program pro Windows nebo Mac",
 webfree: "Bez Premium to jde jen v programu pro počítač, webová stránka se k veřejným playlistům nedostane.", webfreed: "(jen v programu ke stažení)",
 g1: "Otevři", g2: "založ projekt a zapni YouTube Data API v3 (Enable).", g3: "V části", g4: "vyplň název, zvol External a pod Audience přidej svůj mail mezi Test users.", g5: "V části Clients vytvoř klienta typu Web application a do Authorized redirect URIs vlož přesně:", g6: "Zkopíruj Client ID a vlož ho sem:",
 gwhy: "Každý si zakládá vlastní, zdarma. Google při přihlášení upozorní, že aplikace není ověřená. Je to ta tvoje, takže pokračuj. (Limit od Googlu: asi 100 nových skladeb ze Spotify do YouTube Music za den.)", gid: "Client ID, končí na apps.googleusercontent.com",
 e_bad_google_id: "Tohle není Client ID od Googlu. Končí na .apps.googleusercontent.com.", e_yt_quota: "Denní limit YouTube je vyčerpaný. Hotová práce je uložená a zbytek se dodělá zítra.", e_yt_api_off: "V projektu na Google Cloud není zapnuté YouTube Data API v3. Zapni ho a zkus to za pár minut znovu.", e_yt_scope: "Při přihlášení ke Googlu je potřeba povolit správu YouTube účtu. Přihlas se znovu a zaškrtni to.", e_yt_no_channel: "Tenhle Google účet nemá kanál na YouTube, bez něj nejdou playlisty upravovat. Založ ho na youtube.com a přihlas se znovu.",
 damaged: "Uložená data nešla přečíst, je potřeba se přihlásit znovu."
},
en: {
 next: "Next sync {t}", soon: "Sync starts in a moment", off: "Automatic sync is off", setup: "Connect both accounts and pick playlists", nopair: "Pick which playlists belong together", working: "Syncing now",
 lastok: "Last finished {t}.", never: "Nothing has been synced yet.", now: "Sync now", stop: "Stop",
 connect: "Connect", disconnect: "Disconnect account", connected: "Connected account", again: "Sign in again",
 sp1: "Open", sp2: "and create an app. Any name works, tick Web API.", sp3: "Paste exactly this into Redirect URIs:", sp4: "Copy the Client ID and paste it here:",
 spwhy: "Spotify allows only a few people per app like this, so everyone creates their own. It is free, but your account needs Premium.", clientid: "Client ID, 32 characters",
 spage: "Spotify wants a new sign in every 6 months, here by {t}.",
 prem: "With Premium", premd: "(both ways, private playlists too, any length)", free: "Without Premium", freed: "(only from Spotify to YouTube Music, only public playlists, only the first 100 songs)",
 free1: "You do not sign in to Spotify or create anything. For each pair you just paste a link to your public playlist.", freeon: "Continue without Premium", freewho: "Without Premium, through public links", toprem: "Switch to Premium",
 freetip: "Want both ways without your own Premium? Spotify allows someone with Premium to lend you their Client ID. They add you by email in User Management of their app (5 people at most) and you pick With Premium.",
 splink: "Link to a public playlist", splinkh: "In Spotify: Share, Copy link to playlist. It must be public.", freeonly: "This direction needs Premium", free100: "Without Premium only the first 100 songs are visible. Anything further down is not carried over.",
 e_bad_link: "This is not a playlist link. It should look like open.spotify.com/playlist/ followed by 22 characters.", e_not_public: "The playlist cannot be opened. Check the link and make the playlist public in Spotify.", e_spotify_changed: "Spotify changed its page and the program cannot read it. Get a newer version or use With Premium.", e_needs_premium: "This needs the With Premium option.",
 ytwhy: "A separate browser window opens. Sign in to the Google account you use in YouTube Music and the window closes by itself.", ytwait: "Waiting for you to sign in in the open window", cancel: "Cancel",
 ytalt: "Window not working? Paste headers by hand", ytaltd: "On music.youtube.com open the developer tools (F12), the Network tab, click any browse request and copy all of its request headers.", paste: "Use headers",
 pairs: "Linked playlists", add: "Add a pair", newlist: "Create a new one with the same name", choose: "Pick a playlist", save: "Link", loading: "Loading playlists from both services",
 empty: "Nothing yet. Add the first pair of playlists and the sync starts by itself.", both: "Both ways", sp2yt: "Only from Spotify to YouTube Music", yt2sp: "Only from YouTube Music to Spotify",
 deletes: "Sync removals too", active: "On", remove: "Unlink", surerem: "Unlink this pair? The songs stay in both playlists.", linked: "{n} matched",
 lost: "Songs not found ({n})", lostd: "The same recording was not found on the other service. It is tried again in a week.", onsp: "is on Spotify", onyt: "is on YouTube Music",
 result: "{t}: {a} added, {r} removed.", nochange: "{t}: no changes.",
 settings: "Settings", auto: "Sync automatically", every: "How often", h6: "4 times a day", h12: "Twice a day", h24: "Once a day", autostart: "Start when I sign in to the computer (in the background)",
 bg: "You can close this window, the program keeps running in the background. If the computer was off, a missed sync is caught up.", quit: "Quit completely", quitted: "The program has quit. You can close this window.", gone: "The program is not running. Start it again.",
 cloud: "Run on GitHub instead of this computer", cloudd: "The sync then runs even when the computer is off. Create the secret text and store it in your repository as a secret named SYNC_CONFIG. The README has the steps.",
 cloudw: "The text holds the sign in to both accounts, for Google to the whole account. It belongs only in Secrets, never in a file or a message.", cloudb: "Create the text for GitHub", copy: "Copy the secret text", copied: "Copied. Once it is stored on GitHub, turn automatic sync off here so that it does not run twice.",
 s_connecting: "Connecting", s_reading: "Reading playlist: {side}", s_matching: "Searching {side}: {artist}, {title} ({n} of {total})", s_removing: "Removing from {side}: {count}", s_checking: "Checking {side}",
 e_need_login: "{service}: the sign in has expired. Sign in again above.", e_rate_limited: "{service} says there were too many requests. Finished work is saved, the rest follows later.", e_offline: "{service} cannot be reached. Check the internet connection.",
 e_service: "{service} returned an error ({status}). It will be tried again.", e_brake: "{count} of {total} songs vanished from {side} at once. Nothing was changed, to be safe. Did you really remove them?", brakeok: "Yes, continue",
 e_playlist_gone: "The playlist on {service} no longer exists. Unlink the pair and create a new one.", e_spotify_403: "Spotify refused access. Check that the account has Premium and that the playlist is yours.", e_youtube_changed: "YouTube Music returned something unexpected. If it lasts, get a newer version.",
 e_not_owner: "The playlist on {service} is not yours, so songs cannot be removed from it.", e_login_cancelled: "The sign in was not finished.", e_no_browser: "Chrome, Edge or Brave was not found. Paste the headers by hand instead.", e_bad_client_id: "The Client ID has 32 characters, only digits and letters a to f.",
 e_bad_headers: "The text has no YouTube Music cookie. Copy all of the request headers.", e_other_account: "You signed in with a different Spotify account than in this program.", e_pick_playlist: "Pick a playlist on at least one side.", e_pair_exists: "One of these playlists is already linked.",
 e_autostart_blocked: "The administrator of this computer does not allow starting at sign in.", e_stopped: "Stopped. Finished work is saved.", e_unexpected: "Unexpected error ({detail}).", e_bad_request: "That did not work. Start the program again.",
 webbg: "The web version works only while this page is open. A missed sync is caught up as soon as you open the page again. Everything stays in this browser.", webprog: "Want syncing in the background, or without Spotify Premium? Download the program for Windows or Mac",
 webfree: "Without Premium it works only in the desktop program, a web page cannot reach the public playlists.", webfreed: "(only in the program to download)",
 g1: "Open", g2: "create a project and enable YouTube Data API v3.", g3: "In", g4: "fill in a name, choose External and add your email to Test users under Audience.", g5: "Under Clients create a client of the type Web application and paste exactly this into Authorized redirect URIs:", g6: "Copy the Client ID and paste it here:",
 gwhy: "Everyone creates their own, for free. While signing in, Google warns that the app is not verified. It is your own app, so continue. (Google's limit: about 100 new songs a day from Spotify to YouTube Music.)", gid: "Client ID, ends with apps.googleusercontent.com",
 e_bad_google_id: "This is not a Google Client ID. It ends with .apps.googleusercontent.com.", e_yt_quota: "The daily YouTube limit is used up. Finished work is saved and the rest follows tomorrow.", e_yt_api_off: "YouTube Data API v3 is not enabled in your Google Cloud project. Enable it and try again in a few minutes.", e_yt_scope: "The Google sign in has to include managing your YouTube account. Sign in again and tick it.", e_yt_no_channel: "This Google account has no YouTube channel and playlists cannot be edited without one. Create it on youtube.com and sign in again.",
 damaged: "The saved data could not be read, please sign in again."
}};
const NAMES = {sp: "Spotify", yt: "YouTube Music", spotify: "Spotify", youtube: "YouTube Music"};
try { if (!window.BACKEND && location.hash.length > 1) { sessionStorage.token = location.hash.slice(1); history.replaceState(null, "", "/"); } } catch {}
const token = (() => { try { return sessionStorage.token || ""; } catch { return ""; } })();
let S = null, lists = null, adding = false, note = null, ended = false, dead = false, shown = "", cloudText = null;
const ui = {};                                   // values typed by the user survive a redraw

const lang = () => (S && S.settings.lang) || (/^(cs|sk)/.test(navigator.language) ? "cs" : "en");
function t(key, info = {}) {
  return (TEXT[lang()][key] ?? key).replace(/\{(\w+)\}/g, (_, k) => {
    const v = info[k]; return (k === "side" || k === "service") ? NAMES[v] ?? v : v ?? "";
  });
}
const err = e => t("e_" + e.code, e);
function when(sec) {
  const d = new Date(sec * 1000), today = new Date(), loc = lang() === "cs" ? "cs-CZ" : "en-GB";
  const time = d.toLocaleTimeString(loc, {hour: "2-digit", minute: "2-digit"});
  const days = Math.round((new Date(d).setHours(0,0,0,0) - new Date(today).setHours(0,0,0,0)) / 864e5);
  const cs = lang() === "cs";
  if (!days) return (cs ? "dnes v " : "today at ") + time;
  if (days === 1) return (cs ? "zítra v " : "tomorrow at ") + time;
  if (days === -1) return (cs ? "včera v " : "yesterday at ") + time;
  return d.toLocaleDateString(loc, {day: "numeric", month: "long"}) + (cs ? " v " : " at ") + time;
}
function h(tag, attrs, ...kids) {                 // text always goes in as text, never as HTML
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k in el && typeof v !== "string") el[k] = v;
    else if (v != null && v !== false) el.setAttribute(k, v);
  }
  el.append(...kids.flat().filter(k => k != null && k !== false));
  return el;
}
async function call(path, body) {
  if (window.BACKEND) return window.BACKEND(path, body);   // the web version answers in the browser itself
  const r = await fetch(path, {method: body === undefined ? "GET" : "POST", headers: {"X-Token": token},
    body: body === undefined ? undefined : JSON.stringify(body)});
  return r.json();
}
async function act(path, body = {}) {
  note = null;
  let answer;
  try { answer = await call(path, body); } catch { answer = {error: {code: "bad_request"}}; }
  if (answer.error) note = answer.error;
  await refresh(true);
  return answer;
}
const btn = (text, onclick, cls = "", more = {}) => h("button", {type: "button", class: cls, onclick, ...more}, text);
const SVG = "http://www.w3.org/2000/svg";
function arrows(frame) {                          // green goes right, red comes back
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 32 32"); svg.setAttribute("aria-hidden", "true");
  if (frame) { const r = document.createElementNS(SVG, "rect"); for (const [k, v] of [["width", 32], ["height", 32], ["rx", 9], ["fill", "rgba(0,0,0,.55)"]]) r.setAttribute(k, v); svg.append(r); }
  for (const [d, color] of [["M7 12.5h16l-5-5", "#45f08a"], ["M25 19.5H9l5 5", "#ff6b7d"]]) {
    const p = document.createElementNS(SVG, "path");
    for (const [k, v] of [["d", d], ["stroke", color], ["fill", "none"], ["stroke-width", 2.9], ["stroke-linecap", "round"], ["stroke-linejoin", "round"]]) p.setAttribute(k, v);
    svg.append(p);
  }
  return svg;
}
function cover(side, name) {
  let n = 0;
  for (const c of name) n = (n * 31 + c.codePointAt(0)) % 997;
  const el = h("div", {class: "cover " + side, "aria-hidden": "true"}, ([...name.trim()][0] || "♪").toUpperCase());
  el.style.setProperty("--h", n % 60);
  return el;
}
function field(tag, key, attrs) {
  const el = h(tag, {id: key, ...attrs, oninput: e => ui[key] = e.target.value});
  el.value = ui[key] ?? ""; return el;
}

const programLink = () => h("p", {class: "small"}, h("a", {href: "https://github.com/Berwiin/playlist-sync-YT-Spotify/releases/latest", target: "_blank", rel: "noreferrer", style: "color:inherit"}, t("webprog")));
function spotifyCard() {
  const a = S.accounts.spotify, card = h("div", {class: "glass card sp"}, h("h2", {}, "Spotify"));
  const expired = S.pairs.some(p => p.last?.error?.code === "need_login" && p.last.error.service === "spotify");
  const login = id => act("/api/spotify/login", {client_id: id});
  if (a?.free) card.append(h("p", {class: "who"}, t("freewho")), h("p", {class: "small soft"}, t("freed")),
    h("div", {class: "row"}, btn(t("toprem"), () => { ui.plan = "prem"; act("/api/spotify/logout"); })), h("p", {class: "small soft"}, t("freetip")));
  else if (a) card.append(h("div", {class: "acc"}, cover("sp", a.name), h("div", {}, h("span", {class: "small soft"}, t("connected")), h("p", {class: "who"}, a.name))),
    h("p", {class: "small soft"}, t("spage", {t: new Date((a.since + 180 * 86400) * 1000).toLocaleDateString(lang() === "cs" ? "cs-CZ" : "en-GB", {day: "numeric", month: "long", year: "numeric"})})),
    h("div", {class: "row"}, btn(t("again"), () => login(a.client_id), expired ? "main" : ""), btn(t("disconnect"), () => act("/api/spotify/logout"), "plain")));
  else {
    const plan = ui.plan || "prem";
    card.append(h("div", {class: "plans"}, ["prem", "free"].map(p => h("label", {class: "plan"},
      h("input", {type: "radio", name: "plan", id: "plan" + p, checked: plan === p, onchange: () => { ui.plan = p; draw(true); }}),
      h("span", {}, h("b", {}, t(p)), " ", h("span", {class: "small soft"}, t(S.web && p === "free" ? "webfreed" : p + "d")))))));
    if (plan === "free" && S.web) card.append(h("p", {}, t("webfree")), programLink(), h("p", {class: "small soft"}, t("freetip")));
    else if (plan === "free") card.append(h("p", {}, t("free1")), btn(t("freeon"), () => act("/api/spotify/free"), "main"), h("p", {class: "small soft"}, t("freetip")));
    else card.append(h("ol", {},
      h("li", {}, t("sp1") + " ", h("a", {href: "https://developer.spotify.com/dashboard", target: "_blank", rel: "noreferrer", style: "color:inherit"}, "developer.spotify.com/dashboard"), " " + t("sp2")),
      h("li", {}, t("sp3") + " ", h("code", {}, S.redirect)), h("li", {}, t("sp4"))),
    field("input", "clientid", {type: "text", placeholder: t("clientid"), "aria-label": "Client ID", spellcheck: "false", autocomplete: "off"}),
    h("div", {class: "row", style: "margin-top:10px"}, btn(t("connect"), () => login(ui.clientid || ""), "main")),
    h("p", {class: "small soft"}, t("spwhy")));
  }
  if (S.sp_error) card.append(h("div", {class: "bad", role: "alert"}, err(S.sp_error)));
  return card;
}
function youtubeCard() {
  const a = S.accounts.youtube, card = h("div", {class: "glass card yt"}, h("h2", {}, "YouTube Music"));
  const expired = S.pairs.some(p => p.last?.error?.code === "need_login" && p.last.error.service === "youtube");
  const login = () => act("/api/youtube/login");
  if (S.yt_login.busy) card.append(h("p", {role: "status"}, t("ytwait")), btn(t("cancel"), () => act("/api/youtube/cancel")));
  else if (a) card.append(h("div", {class: "acc"}, cover("yt", a.name), h("div", {}, h("span", {class: "small soft"}, t("connected")), h("p", {class: "who"}, a.name))), h("div", {class: "row"},
    btn(t("again"), login, expired ? "main" : ""), btn(t("disconnect"), () => act("/api/youtube/logout"), "plain")));
  else if (S.web) {
    const link = (text, href) => h("a", {href, target: "_blank", rel: "noreferrer", style: "color:inherit"}, text);
    card.append(h("ol", {}, h("li", {}, t("g1") + " ", link("Google Cloud", "https://console.cloud.google.com/apis/library/youtube.googleapis.com"), ", " + t("g2")),
        h("li", {}, t("g3") + " ", link("Google Auth Platform", "https://console.cloud.google.com/auth/overview"), " " + t("g4")),
        h("li", {}, t("g5") + " ", h("code", {}, S.redirect)), h("li", {}, t("g6"))),
      field("input", "googleid", {type: "text", placeholder: t("gid"), "aria-label": "Google Client ID", spellcheck: "false", autocomplete: "off"}),
      h("div", {class: "row", style: "margin-top:10px"}, btn(t("connect"), () => act("/api/youtube/login", {client_id: ui.googleid || ""}), "main")),
      h("p", {class: "small soft"}, t("gwhy")));
  } else card.append(h("p", {}, t("ytwhy")), btn(t("connect"), login, "main"));
  if (S.yt_login.error) card.append(h("div", {class: "bad", role: "alert"}, err(S.yt_login.error)));
  if (!a && !S.yt_login.busy && !S.web) card.append(h("details", {open: !!ui.alt, ontoggle: e => ui.alt = e.target.open}, h("summary", {}, t("ytalt")),
    h("p", {class: "small"}, t("ytaltd")), field("textarea", "raw", {"aria-label": t("ytalt"), spellcheck: "false"}),
    btn(t("paste"), async () => { const r = await act("/api/youtube/paste", {text: ui.raw || ""}); if (!r.error) { ui.raw = ""; refresh(true); } })));
  return card;
}
function pairCard(p) {
  const change = more => act("/api/pairs/save", {id: p.id, mode: p.mode, deletes: p.deletes, on: p.on, ...more});
  const dir = [["yt2sp", "←"], ["both", "⇄"], ["sp2yt", "→"]];
  const at = {yt2sp: 0, both: 1, sp2yt: 2}[p.mode], slider = h("i", {});
  slider.style.setProperty("--at", ui["at" + p.id] ?? at);   // drawn in its old place first, so that it glides to the new one
  if (ui["at" + p.id] !== at) requestAnimationFrame(() => requestAnimationFrame(() => slider.style.setProperty("--at", at)));
  ui["at" + p.id] = at;
  const card = h("div", {class: "glass pair"}, h("div", {class: "wire"},
    h("div", {class: "end"}, cover("sp", p.sp_name), h("div", {}, h("span", {class: "lab sp"}, "Spotify"), h("b", {}, p.sp_name))),
    h("div", {class: "dir", role: "group"}, slider, dir.map(([m, s]) => btn(s, () => change({mode: m}), "", {disabled: S.free && m !== "sp2yt", title: S.free && m !== "sp2yt" ? t("freeonly") : t(m), "aria-label": t(m), "aria-pressed": String(p.mode === m)}))),
    h("div", {class: "end r"}, cover("yt", p.yt_name), h("div", {}, h("span", {class: "lab yt"}, "YouTube Music"), h("b", {}, p.yt_name)))));
  if (S.running === p.id) {
    const g = S.progress;
    card.append(h("progress", g.total ? {max: g.total, value: g.n || 0} : {}), h("p", {class: "small", role: "status"}, t("s_" + g.step, g)));
  } else if (p.last?.error) {
    const e = p.last.error;
    card.append(h("div", {class: "bad", role: "alert"}, h("div", {}, err(e)), e.code === "brake" && btn(t("brakeok"), () => act("/api/sync", {pair: p.id, allow: true}))));
  } else if (p.last) {
    const d = p.last.done, a = d.added_sp + d.added_yt, r = d.removed_sp + d.removed_yt, at = when(p.last.at);
    const text = t(a + r ? "result" : "nochange", {t: at[0].toUpperCase() + at.slice(1), a, r});
    card.append(h("p", {class: "small", style: "margin-top:12px"}, text, " ", h("span", {class: "soft"}, t("linked", {n: p.linked}) + ".")));
  }
  if (S.free && p.linked + p.failed.length >= 100) card.append(h("p", {class: "small soft"}, t("free100")));
  if (p.failed.length) card.append(h("details", {open: !!ui["lost" + p.id], ontoggle: e => ui["lost" + p.id] = e.target.open}, h("summary", {}, t("lost", {n: p.failed.length})),
    h("p", {class: "small soft"}, t("lostd")), h("ul", {class: "lost small"}, p.failed.map(f => h("li", {}, `${f.artist}: ${f.title} `, h("span", {class: "soft"}, `(${t("on" + f.side)})`))))));
  card.append(h("div", {class: "foot"}, h("div", {class: "row", style: "gap:20px"},
      h("label", {class: "check"}, h("input", {type: "checkbox", checked: p.on !== false, onchange: e => change({on: e.target.checked})}), t("active")),
      h("label", {class: "check"}, h("input", {type: "checkbox", checked: !!p.deletes, onchange: e => change({deletes: e.target.checked})}), t("deletes"))),
    btn(t("remove"), () => confirm(t("surerem")) && act("/api/pairs/delete", {id: p.id}), "plain", {disabled: S.running === p.id})));
  return card;
}
function addCard() {
  if (!lists) return h("div", {class: "glass pair", role: "status"}, t("loading"));
  const pick = side => {
    const el = h("select", {id: "pick" + side, onchange: e => { ui["pick" + side] = e.target.value; draw(true); }},
      h("option", {value: ""}, t("choose")), h("option", {value: "new"}, "+ " + t("newlist")),
      lists[side].map(p => h("option", {value: p.id}, p.name + (p.count != null ? ` (${p.count})` : ""))));
    el.value = ui["pick" + side] || ""; return h("div", {}, h("label", {class: "lab " + side, for: "pick" + side}, NAMES[side]), el);
  };
  const link = () => h("div", {}, h("label", {class: "lab sp", for: "splink"}, "Spotify: " + t("splink")),
    h("input", {id: "splink", type: "text", value: ui.picksp || "", placeholder: "https://open.spotify.com/playlist/", spellcheck: "false", autocomplete: "off",
      oninput: e => { ui.picksp = e.target.value; document.getElementById("link").disabled = !(ui.picksp && ui.pickyt); }}), h("p", {class: "small soft"}, t("splinkh")));
  const a = ui.picksp, b = ui.pickyt, ready = a && b && !(a === "new" && b === "new");
  const name = (side, id) => lists[side].find(p => p.id === id)?.name || "";
  return h("div", {class: "glass pair"}, h("div", {class: "new"}, S.free ? link() : pick("sp"), pick("yt")), h("div", {class: "row", style: "margin-top:14px"},
    btn(t("save"), async () => {
      const a = ui.picksp, b = ui.pickyt;
      const r = await act("/api/pairs/save", {sp: a === "new" ? "" : a, yt: b === "new" ? "" : b, sp_name: name("sp", a), yt_name: name("yt", b), mode: S.free ? "sp2yt" : "both", deletes: false});
      if (!r.error) { adding = false; ui.picksp = ui.pickyt = ""; act("/api/sync"); }
    }, "main", {disabled: !ready, id: "link"}), btn(t("cancel"), () => { adding = false; draw(true); })));
}
async function openAdd() {
  ui.picksp = ui.pickyt = "";
  adding = true; lists = null; note = null; draw(true);
  const r = await call("/api/playlists").catch(() => ({error: {code: "bad_request"}}));
  if (r.error) { note = r.error; adding = false; } else lists = r;
  draw(true);
}
function settingsCard() {
  const s = S.settings, set = body => act("/api/settings", body);
  const often = h("select", {id: "hours", style: "width:auto", onchange: e => set({hours: +e.target.value})}, [6, 12, 24].map(n => h("option", {value: String(n)}, t("h" + n))));
  often.value = s.hours;
  return h("section", {}, h("div", {class: "head"}, h("h2", {}, t("settings"))), h("div", {class: "glass card set"},
    h("div", {}, h("label", {class: "check"}, h("input", {type: "checkbox", checked: s.auto, onchange: e => set({auto: e.target.checked})}), t("auto"))),
    h("div", {class: "row"}, h("label", {for: "hours"}, t("every")), often),
    S.web ? [h("p", {class: "small soft"}, t("webbg")), programLink()] : [h("div", {}, h("label", {class: "check"}, h("input", {type: "checkbox", checked: s.autostart, onchange: e => set({autostart: e.target.checked})}), t("autostart"))),
    h("p", {class: "small soft"}, t("bg")), btn(t("quit"), () => { ended = true; call("/api/quit", {}).catch(() => {}); draw(true); })]));
}
function cloudCard() {
  if (S.web || !S.accounts.spotify || !S.accounts.youtube || !S.pairs.length) return null;
  return h("section", {}, h("details", {class: "glass card", open: !!ui.cloud, ontoggle: e => ui.cloud = e.target.open}, h("summary", {}, t("cloud")),
    h("p", {}, t("cloudd")), h("div", {class: "bad"}, t("cloudw")), h("div", {class: "row", style: "margin-top:12px"},
    (S.cloud || cloudText) ? btn(t("copy"), async () => {
      cloudText = cloudText || (await call("/api/cloud/text", {})).text;
      await navigator.clipboard.writeText(cloudText); cloudText = null; ui.copied = true; refresh(true);
    }, "main") : btn(t("cloudb"), () => { ui.copied = false; act("/api/cloud/login"); })), ui.copied && h("p", {role: "status"}, t("copied"))));
}
function draw(force) {
  const state = JSON.stringify([S, note, ended, dead, adding, !!lists]);
  if (!force && state === shown) return;
  shown = state;
  document.documentElement.lang = lang();
  const app = document.getElementById("app"), y = scrollY, all = () => [...app.querySelectorAll("button,input,select,textarea,summary,a")];
  const had = document.activeElement, focus = had?.id, place = all().indexOf(had), label = had?.textContent;
  document.body.classList.toggle("lens", LENS);
  if (ended || dead || !S) { app.replaceChildren(h("div", {class: "hero"}, h("h1", {}, S || dead ? t(ended ? "quitted" : "gone") : ""))); return; }
  const both = S.accounts.spotify && S.accounts.youtube, soon = S.next && S.next * 1000 < Date.now() + 45e3;
  const title = S.running ? t("working") : !both ? t("setup") : !S.pairs.length ? t("nopair") : !S.next ? t("off") : soon ? t("soon") : t("next", {t: when(S.next)});
  app.replaceChildren(
    h("header", {class: "glass bar"}, h("div", {class: "brand"}, arrows(true), h("span", {}, "Playlist Sync")),
      h("div", {class: "row"}, S.running ? btn(t("stop"), () => act("/api/stop")) : S.pairs.length && both ? btn(t("now"), () => act("/api/sync"), "main") : null,
        btn(lang() === "cs" ? "English" : "Česky", () => act("/api/settings", {lang: lang() === "cs" ? "en" : "cs"}), "plain"))),
    h("div", {class: "hero"}, h("h1", {}, title), h("p", {}, S.last_ok ? t("lastok", {t: when(S.last_ok)}) : t("never"))),
    ...(S.damaged && !both ? [h("div", {class: "bad", style: "margin-bottom:14px"}, t("damaged"))] : []),
    ...(note ? [h("div", {class: "bad", role: "alert", style: "margin-bottom:14px"}, err(note))] : []),
    h("div", {class: "sides"}, spotifyCard(), youtubeCard(), orb(both)),
    ...(both || S.pairs.length ? [h("section", {}, h("div", {class: "head"}, h("h2", {}, t("pairs")), both && !adding && btn(t("add"), openAdd, S.pairs.length ? "" : "main")),
      adding && addCard(), S.pairs.map(pairCard), !S.pairs.length && !adding && h("p", {class: "soft"}, t("empty")))] : []),
    settingsCard(), ...[cloudCard()].filter(Boolean), h("p", {class: "small soft foot2"}, "Playlist Sync " + S.version));
  const again = focus ? document.getElementById(focus) : place >= 0 ? all()[place] : null;
  if (again && again.tagName === had.tagName && again.textContent === label) again.focus({preventScroll: true});
  scrollTo(0, y);
  if (pressed && performance.now() - pressed.at < 700) swing([...app.querySelectorAll("button")].filter(b => b.textContent === pressed.text)[pressed.n], pressed.at - performance.now());
  light();
}
function orb(both) {
  const el = h("div", {class: "orb" + (S.running ? " run" : both ? "" : " wait"), "aria-hidden": "true"}, arrows());
  if (S.running) el.firstChild.style.animationDelay = -(performance.now() % 1800) + "ms";   // keeps turning through redraws
  return el;
}

// How the glass behaves: the rim follows the pointer, buttons swing after a press, the two big cards tilt a little.
const LENS = !!navigator.userAgentData?.brands?.some(b => b.brand === "Chromium");   // only Chromium can bend what is behind the glass
const FINE = matchMedia("(pointer:fine)").matches, CALM = matchMedia("(prefers-reduced-motion:reduce)").matches;
let mx = -2000, my = -2000, frame = 0, pressed = null;
function light() {
  frame = 0;
  if (!FINE) return;
  const boxes = [...document.querySelectorAll(".glass")].map(el => [el, el.getBoundingClientRect()]);
  for (const [el, r] of boxes) {
    el.style.setProperty("--lx", (mx - r.left).toFixed() + "px");
    el.style.setProperty("--ly", (my - r.top).toFixed() + "px");
    if (CALM || !el.parentElement?.classList.contains("sides")) continue;
    const x = (mx - r.left) / r.width - .5, y = (my - r.top) / r.height - .5, on = Math.abs(x) < .5 && Math.abs(y) < .5 && !el.contains(typingIn());
    el.style.transition = "transform .35s ease-out";
    el.style.transform = on ? `perspective(1200px) rotateX(${(-y * 3).toFixed(2)}deg) rotateY(${(x * 4).toFixed(2)}deg)` : "";
  }
}
const typingIn = () => /INPUT|TEXTAREA/.test(document.activeElement?.tagName || "") ? document.activeElement : null;
const ask = () => { frame ||= requestAnimationFrame(light); };
addEventListener("pointermove", e => { mx = e.clientX; my = e.clientY; ask(); }, {passive: true});
addEventListener("scroll", ask, {passive: true});
function swing(b, delay = 0) {
  if (!b || CALM) return;
  b.classList.remove("jelly"); void b.offsetWidth;
  b.style.animationDelay = delay + "ms"; b.classList.add("jelly");
}
addEventListener("pointerup", e => {
  const b = e.target.closest?.("button");
  if (!b || b.disabled) return;
  pressed = {text: b.textContent, at: performance.now(), n: [...document.querySelectorAll("button")].filter(x => x.textContent === b.textContent).indexOf(b)};
  swing(b);
});

async function refresh(force) {
  if (ended) return;
  try { const r = await call("/api/state"); if (r.error) throw 0; S = r; dead = false; } catch { dead = true; }
  const typing = ["TEXTAREA", "SELECT"].includes(document.activeElement?.tagName) || document.activeElement?.type === "text";
  if (force || !typing || dead) draw(force);
}
refresh(true);
setInterval(refresh, 1500);
