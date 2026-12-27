<p align="center"><img src="docs/icon.png" width="96" alt=""></p>
<h1 align="center">Playlist Sync</h1>
<p align="center">Spotify ⇄ YouTube Music, automaticky dvakrát denně<br>Spotify ⇄ YouTube Music, automatically twice a day</p>
<p align="center"><a href="#čeština">Čeština</a> · <a href="#english">English</a></p>

![Okno aplikace](docs/app.png)

## Čeština

Vybereš si playlist na Spotify, playlist na YouTube Music a program je udržuje stejné. Co přidáš na jedné straně, objeví se na druhé.

### Stažení

V [Releases](../../releases/latest) si stáhni:

| Systém | Soubor | Spuštění |
|---|---|---|
| Windows 10 a 11 | `PlaylistSync.exe` | Neinstaluje se a nechce práva správce. Když se ozve SmartScreen, klikni na **Další informace** a **Přesto spustit**. |
| Mac s čipem Apple | `PlaylistSync-Mac.zip` | Rozbal a otevři. Poprvé povol v **Nastavení systému → Soukromí a zabezpečení → Přesto otevřít**. |

Program není podepsaný placeným certifikátem, proto ta varování.

Nebo použij [webovou verzi](https://berwiin.github.io/playlist-sync-YT-Spotify/), ta se nestahuje vůbec.

### Co si vybrat

| | Program | Webová verze |
|---|---|---|
| Stahování | jeden soubor | nic, běží i v telefonu |
| Automatika | na pozadí, i bez okna | jen s otevřenou stránkou, zmeškané dožene po otevření |
| Spotify bez Premium | ano, s omezením | ne (jen s půjčeným Client ID) |
| YouTube Music | jen přihlášení | vlastní Client ID od Googlu, jednorázově asi 10 minut |
| Nové skladby do YouTube Music | bez pevného limitu | asi 100 za den |

### První nastavení programu (asi 5 minut)

Program nabízí u Spotify dvě možnosti:

| | S Premium | Bez Premium |
|---|---|---|
| Směr | oběma směry nebo jen jedním | jen ze Spotify do YouTube Music |
| Playlisty | i soukromé | jen veřejné |
| Délka playlistu | bez omezení | jen prvních 100 skladeb |
| Nastavení | vlastní Client ID | stačí odkaz na playlist |

**Spotify s Premium**

1. Otevři [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) a klikni na **Create app**. Název i popis si vymysli, zaškrtni **Web API**.
2. Do **Redirect URIs** vlož adresu, kterou ti ukáže program, obvykle `http://127.0.0.1:43117/callback`.
3. Zkopíruj **Client ID** do programu a klikni na **Připojit**. Client Secret není potřeba.

**Spotify bez Premium**

1. Zvol **Bez Premium** a klikni na **Pokračovat bez Premium**. Nikam se nepřihlašuješ.
2. U každé dvojice vlož odkaz na svůj playlist (Sdílet, Kopírovat odkaz na playlist). Playlist musí být ve Spotify veřejný.

Spotify přidává nové skladby na konec, takže u playlistu delšího než 100 skladeb se nové přírůstky nepřenesou. Pomůže ho rozdělit na kratší.

Tahle možnost čte veřejný přehrávač, který Spotify nabízí k vložení na weby. Není to oficiální rozhraní pro programy a podmínky Spotify automatické čtení stránek omezují, takže ho používej s rozumem a počítej s tím, že může přestat fungovat.

Chceš oba směry bez vlastního Premium? Spotify povoluje, aby ti Client ID půjčil někdo, kdo Premium má. Ve své aplikaci tě přidá v **User Management** (nejvýš 5 lidí) a ty zvolíš možnost **S Premium**.

**YouTube Music**

1. Klikni na **Připojit**. Otevře se samostatné okno Chromu, Edge nebo Brave.
2. Přihlas se ke svému Google účtu, okno se samo zavře.

Pak už jen **Přidat dvojici**, vybrat playlisty a hotovo.

### Nastavení webové verze

1. **Spotify:** stejně jako u programu s Premium, jen do **Redirect URIs** vlož adresu, kterou ukáže stránka.
2. **Google:** v [Google Cloud](https://console.cloud.google.com/apis/library/youtube.googleapis.com) založ projekt a zapni **YouTube Data API v3**.
3. V [Google Auth Platform](https://console.cloud.google.com/auth/overview) vyplň název, zvol **External** a pod **Audience** přidej svůj mail mezi **Test users**.
4. V části **Clients** vytvoř klienta typu **Web application**, do **Authorized redirect URIs** vlož adresu ze stránky a zkopíruj **Client ID** zpátky.
5. Při přihlášení Google upozorní, že aplikace není ověřená. Je to ta tvoje, takže pokračuj.

Webová verze nemá žádný server. Přihlášení i seznam propojení zůstávají v tvém prohlížeči a stránka mluví přímo se Spotify a YouTube. Na cizím nebo společném počítači ji nepoužívej. Když vymažeš data prohlížeče, propojení si nastavíš znovu.

### Jak se to chová

* **Směr** si volíš u každé dvojice: oběma směry, nebo jen jedním.
* **Mazání** se ve výchozím stavu nepřenáší. Zapneš ho u dvojice volbou **Přenášet i mazání**.
* **Pojistka:** když z playlistu najednou zmizí velká část skladeb, program nic nesmaže a zeptá se. Bývá to výpadek služby.
* **Jiné verze** (live, remix, akustická, zrychlená) nebere jako stejnou skladbu. Co nenajde, vypíše a za týden zkusí znovu.
* **Pořadí** skladeb nesrovnává, nové přidává na konec.
* **Oblíbené skladby** a podcasty neumí, jen běžné playlisty.
* Okno můžeš zavřít, program běží na pozadí. Zapni **Spouštět po přihlášení k počítači** a nemusíš na něj myslet.
* S Premium vyžaduje Spotify **nové přihlášení každých 6 měsíců**. Program ti ukáže, do kdy.

### Kde jsou moje účty

V programu ani v tomhle repozitáři žádný účet není. Přihlášení se ukládá jen na tvém počítači:

| Systém | Složka |
|---|---|
| Windows | `%LOCALAPPDATA%\PlaylistSync` (přihlášení je zašifrované pro tvůj účet Windows) |
| Mac | `~/Library/Application Support/PlaylistSync` (čitelné jen pro tvůj účet, nešifrované) |

Soubor `PlaylistSync.exe` proto můžeš komukoliv poslat. Tuhle složku nikdy.

### Běh na GitHubu bez zapnutého počítače

1. Účty a dvojice nastav nejdřív v programu.
2. Udělej si kopii repozitáře (**Fork**) a v záložce **Actions** povol workflow **Sync**.
3. V programu otevři **Běh na GitHubu místo počítače**, vygeneruj text a zkopíruj ho.
4. Ve své kopii otevři **Settings → Secrets and variables → Actions → New repository secret**, název `SYNC_CONFIG`, vlož text.
5. V **Actions → Sync** klikni na **Run workflow** a zkontroluj, že doběhl zeleně.
6. V programu vypni automatiku, ať synchronizace neběží dvakrát.

> **Než to uděláš:** secret obsahuje přihlášení ke Google účtu, ne jen k YouTube Music. GitHub ho nikomu neukáže, ale kdo může měnit kód ve tvé kopii, dostane se i k němu. Bezpečnější je běh na vlastním počítači, případně samostatný Google účet jen na hudbu.

Ve veřejném repozitáři je běh na GitHubu zdarma. V soukromém se počítá do měsíčního limitu minut a po jeho vyčerpání se nic nespustí.

Google může přihlášení ze serverů GitHubu časem zneplatnit. Workflow pak skončí červeně, GitHub ti pošle mail a text vygeneruješ znovu. Po změně dvojic ho vygeneruj taky znovu. Paměť synchronizace se ukládá zašifrovaně do větve `sync-state` a ve výpisu jsou jen počty.

### Co je dobré vědět

* YouTube Music nemá oficiální rozhraní pro aplikace. Program používá neoficiální knihovnu [ytmusicapi](https://github.com/sigma67/ytmusicapi), takže po změně na straně Googlu může přestat fungovat, než vyjde oprava.
* Program je pro osobní použití a nepatří Spotify ani Googlu.

## English

Pick a playlist on Spotify and one on YouTube Music and the program keeps them the same. What you add on one side shows up on the other.

### Download

Get `PlaylistSync.exe` (Windows 10 and 11, no installation, no administrator rights) or `PlaylistSync-Mac.zip` (Apple silicon) from [Releases](../../releases/latest). The program is not signed with a paid certificate, so Windows asks for **More info → Run anyway** and macOS for **System Settings → Privacy & Security → Open Anyway**.

There is also a [web version](https://berwiin.github.io/playlist-sync-YT-Spotify/) with nothing to download. It works only while the page is open (a missed sync is caught up when you open it), needs Spotify Premium or a lent Client ID, needs your own Google Client ID and can add about 100 new songs a day to YouTube Music. The page shows the steps. It has no server: everything stays in your browser, so do not use it on a shared computer.

### Setup of the program

1. **Spotify with Premium** (both ways, private playlists too, any length): create an app at [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard), tick **Web API**, paste the redirect address shown in the program (usually `http://127.0.0.1:43117/callback`) and copy the **Client ID** into the program. No client secret is needed.
   **Spotify without Premium** (only from Spotify to YouTube Music, only public playlists, only the first 100 songs): pick **Without Premium** and paste a link to your public playlist for each pair. This reads the player Spotify offers for embedding on websites. It is not an official interface for programs and Spotify's terms restrict automated reading of its pages, so use it sensibly and expect that it may stop working. Someone with Premium can also lend you their Client ID by adding you in **User Management** (5 people at most), which gives you both ways.
2. **YouTube Music**: click **Connect** and sign in to Google in the separate browser window. It closes by itself.
3. **Add a pair**, pick the playlists, done.

### Behaviour

* Each pair syncs both ways or one way. Removals are synced only if you turn that on.
* If a large part of a playlist vanishes at once, nothing is deleted and the program asks first.
* Live, remix, acoustic and sped up versions are not treated as the same song. Songs that were not found are listed and tried again in a week.
* Order is not synced. Liked songs and podcasts are not supported.
* With Premium, Spotify requires a new sign in every 6 months.

### Your accounts

Neither the program nor this repository contains any account. Your sign in stays on your computer in `%LOCALAPPDATA%\PlaylistSync` (encrypted for your Windows user) or `~/Library/Application Support/PlaylistSync` (readable only by your user, not encrypted). You can share the program, never that folder.

### Running on GitHub

Set everything up in the program, fork this repository, enable the **Sync** workflow, create the text under **Run on GitHub instead of this computer** and store it as the repository secret `SYNC_CONFIG`. The secret holds a sign in to your whole Google account, so running on your own computer is the safer choice. If Google ends the session, the workflow fails and you create the text again.

### Running from source

```
pip install -r requirements.txt
python run.py
python -m pytest tests
```

YouTube Music has no official API for apps. This project relies on the unofficial [ytmusicapi](https://github.com/sigma67/ytmusicapi) and can break when Google changes something. For personal use, not affiliated with Spotify or Google. MIT license.
