#!/usr/bin/env python3
"""
ArtBola v26 — Auto-Downloader Logo Asli Klub, Liga & Turnamen
Sumber: https://football-logos.cc/ (All Football Logos)

Cara pakai:
  python download_logos.py              # Unduh semua logo yang belum ada
  python download_logos.py --force      # Timpa ulang semua logo
  python download_logos.py --size 256   # Pilih ukuran PNG (128, 256, 512)
"""

import argparse
import html as html_mod
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://football-logos.cc"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/png,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
    "Referer": "https://football-logos.cc/",
}

# Halaman liga untuk mengambil logo liga (12 liga)
LEAGUE_PAGES = [
    ("england/english-premier-league", "premier-league", "Premier League"),
    ("england/efl-championship", "efl-championship", "EFL Championship"),
    ("spain/la-liga", "la-liga", "La Liga"),
    ("spain/la-liga-2", "la-liga-2", "La Liga 2"),
    ("italy/serie-a", "serie-a", "Serie A"),
    ("italy/serie-b", "serie-b", "Serie B"),
    ("germany/bundesliga", "bundesliga", "Bundesliga"),
    ("germany/2-bundesliga", "2-bundesliga", "2. Bundesliga"),
    ("france/ligue-1", "ligue-1", "Ligue 1"),
    ("france/ligue-2", "ligue-2", "Ligue 2"),
    ("portugal/primeira-liga", "primeira-liga", "Primeira Liga"),
    ("portugal", "liga-portugal-2", "Liga Portugal 2"),
]

# Halaman negara utama (berisi SEMUA klub dari semua divisi di negara tsb)
MAIN_COUNTRY_PAGES = [
    ("england", "england"),
    ("spain", "spain"),
    ("italy", "italy"),
    ("germany", "germany"),
    ("france", "france"),
    ("portugal", "portugal"),
]

# Halaman negara untuk klub-klub UEFA tambahan
COUNTRY_PAGES = [
    ("netherlands", "netherlands"),
    ("turkey", "turkey"),
    ("belgium", "belgium"),
    ("scotland", "scotland"),
    ("greece", "greece"),
    ("ukraine", "ukraine"),
    ("czech-republic", "czechia"),
    ("austria", "austria"),
    ("switzerland", "switzerland"),
    ("serbia", "serbia"),
    ("croatia", "croatia"),
    ("denmark", "denmark"),
]

# Daftar turnamen & piala domestik (dicocokkan dari halaman tournaments/ & negara, plus fallback URL)
TOURNAMENT_TARGETS = [
    ("ucl", "UEFA Champions League", ["uefa champions league"], "tournaments/uefa-champions-league"),
    ("uel", "UEFA Europa League", ["uefa europa league"], "tournaments/uefa-europa-league"),
    ("uecl", "UEFA Conference League", ["uefa conference league"], "tournaments/uefa-conference-league"),
    ("fa-cup", "FA Cup", ["fa cup"], "england/fa-cup"),
    ("copa-del-rey", "Copa del Rey", ["copa del rey"], "spain/copa-del-rey"),
    ("coppa-italia", "Coppa Italia", ["coppa italia"], "italy/coppa-italia"),
    ("dfb-pokal", "DFB-Pokal", ["dfb pokal", "dfb-pokal"], "germany/dfb-pokal"),
    ("coupe-de-france", "Coupe de France", ["french cup", "coupe de france"], "france/french-cup"),
    ("taca-de-portugal", "Taca de Portugal", ["taca de portugal"], "portugal/taca-de-portugal"),
]

DIRECT_CLUB_URLS = {
    "stuttgart": f"{BASE_URL}/germany/vfb-stuttgart/",
    "eibar": f"{BASE_URL}/spain/eibar/",
    "dunkerque": f"{BASE_URL}/france/dunkerque/",
    "clermont": f"{BASE_URL}/france/clermont-foot/",
}

# Alias nama klub ArtBola -> variasi nama di football-logos.cc
CLUB_ALIASES = {
    "barcelona": ["fc barcelona", "barcelona"],
    "realmadrid": ["real madrid"],
    "atletico": ["atletico madrid", "atletico de madrid"],
    "athletic": ["athletic club", "athletic bilbao"],
    "realsociedad": ["real sociedad"],
    "betis": ["real betis", "betis"],
    "valencia": ["valencia", "valencia cf"],
    "osasuna": ["osasuna", "ca osasuna"],
    "girona": ["girona", "girona fc"],
    "sevilla": ["sevilla", "sevilla fc"],
    "mallorca": ["mallorca", "rcd mallorca"],
    "getafe": ["getafe", "getafe cf"],
    "celta": ["celta", "celta vigo", "rc celta"],
    "alaves": ["alaves", "deportivo alaves"],
    "espanyol": ["espanyol", "rcd espanyol"],
    "rayo": ["rayo vallecano"],
    "villarreal": ["villarreal"],
    "laspalmas": ["las palmas", "ud las palmas"],
    "leganes": ["leganes", "cd leganes"],
    "valladolid": ["valladolid", "real valladolid"],
    "deportivo": ["deportivo la coruna", "deportivo", "rc deportivo"],
    "racing": ["racing santander", "real racing club"],
    "sportinggijon": ["sporting gijon", "real sporting"],
    "realoviedo": ["real oviedo", "oviedo"],
    "zaragoza": ["real zaragoza", "zaragoza"],
    "burgos": ["burgos", "burgos cf"],
    "cadiz": ["cadiz", "cadiz cf"],
    "almeria": ["almeria", "ud almeria"],
    "granada": ["granada", "granada cf"],
    "levante": ["levante", "levante ud"],
    "elche": ["elche", "elche cf"],
    "eibar": ["eibar", "sd eibar"],
    "tenerife": ["tenerife", "cd tenerife"],
    "huesca": ["huesca", "sd huesca"],
    "albacete": ["albacete"],
    "castellon": ["castellon", "cd castellon"],
    "cordoba": ["cordoba", "cordoba cf"],
    "malaga": ["malaga", "malaga cf"],
    "mirandes": ["mirandes", "cd mirandes"],
    "ferrol": ["racing club ferrol", "racing ferrol", "ferrol"],
    "cartagena": ["fc cartagena", "cartagena"],
    "eldense": ["cd eldense", "eldense"],
    "liverpool": ["liverpool fc", "liverpool"],
    "arsenal": ["arsenal", "arsenal fc"],
    "chelsea": ["chelsea", "chelsea fc"],
    "bournemouth": ["bournemouth", "afc bournemouth"],
    "brentford": ["brentford", "brentford fc"],
    "everton": ["everton", "everton fc"],
    "fulham": ["fulham", "fulham fc"],
    "mancity": ["manchester city"],
    "manutd": ["manchester united"],
    "tottenham": ["tottenham", "tottenham hotspur"],
    "newcastle": ["newcastle united", "newcastle"],
    "astonvilla": ["aston villa"],
    "westham": ["west ham", "west ham united"],
    "brighton": ["brighton", "brighton hove albion"],
    "wolves": ["wolverhampton wanderers", "wolverhampton", "wolves"],
    "crystalpalace": ["crystal palace"],
    "nottingham": ["nottingham forest"],
    "leicester": ["leicester", "leicester city"],
    "ipswich": ["ipswich", "ipswich town"],
    "southampton": ["southampton"],
    "leeds": ["leeds united", "leeds"],
    "sheffutd": ["sheffield united"],
    "sheffwed": ["sheffield wednesday"],
    "westbrom": ["west bromwich albion", "west brom"],
    "coventry": ["coventry city", "coventry"],
    "hull": ["hull city", "hull"],
    "bristolcity": ["bristol city"],
    "norwich": ["norwich city", "norwich"],
    "stoke": ["stoke city", "stoke"],
    "swansea": ["swansea city", "swansea"],
    "cardiff": ["cardiff city", "cardiff"],
    "qpr": ["queens park rangers", "qpr"],
    "oxford": ["oxford united"],
    "plymouth": ["plymouth argyle"],
    "portsmouth": ["portsmouth"],
    "derby": ["derby county"],
    "luton": ["luton town"],
    "preston": ["preston north end"],
    "blackburn": ["blackburn rovers"],
    "middlesbrough": ["middlesbrough"],
    "millwall": ["millwall"],
    "watford": ["watford"],
    "burnley": ["burnley"],
    "sunderland": ["sunderland"],
    "birmingham": ["birmingham city"],
    "wrexham": ["wrexham afc", "wrexham"],
    "charlton": ["charlton athletic"],
    "inter": ["inter", "inter milan", "internazionale"],
    "milan": ["milan", "ac milan"],
    "napoli": ["napoli", "ssc napoli"],
    "roma": ["as roma", "roma"],
    "juventus": ["juventus"],
    "atalanta": ["atalanta"],
    "lazio": ["lazio", "ss lazio"],
    "fiorentina": ["fiorentina"],
    "bologna": ["bologna"],
    "torino": ["torino"],
    "udinese": ["udinese"],
    "genoa": ["genoa"],
    "cagliari": ["cagliari"],
    "empoli": ["empoli"],
    "lecce": ["lecce"],
    "verona": ["hellas verona", "verona"],
    "parma": ["parma"],
    "como": ["como 1907", "como"],
    "venezia": ["venezia"],
    "monza": ["ac monza", "monza"],
    "sassuolo": ["sassuolo"],
    "pisa": ["pisa", "pisa sc"],
    "spezia": ["spezia", "spezia calcio"],
    "cremonese": ["cremonese"],
    "palermo": ["palermo"],
    "bari": ["bari", "ssc bari"],
    "sampdoria": ["sampdoria"],
    "brescia": ["brescia", "union brescia"],
    "salernitana": ["salernitana"],
    "frosinone": ["frosinone calcio", "frosinone"],
    "modena": ["modena"],
    "catanzaro": ["catanzaro"],
    "cesena": ["cesena fc", "cesena"],
    "juvestabia": ["juve stabia"],
    "mantova": ["mantova 1911", "mantova"],
    "reggiana": ["reggiana"],
    "cosenza": ["cosenza"],
    "sudtirol": ["suditrol", "sudtirol", "fc sudtirol"],
    "cittadella": ["cittadella"],
    "carrarese": ["carrarese calcio", "carrarese"],
    "bayern": ["bayern munich", "fc bayern munich", "bayern munchen"],
    "leverkusen": ["bayer leverkusen", "bayer 04 leverkusen"],
    "dortmund": ["borussia dortmund"],
    "leipzig": ["rb leipzig"],
    "frankfurt": ["eintracht frankfurt"],
    "stuttgart": ["vfb stuttgart", "stuttgart"],
    "freiburg": ["freiburg", "sc freiburg"],
    "hoffenheim": ["hoffenheim", "tsg hoffenheim"],
    "werder": ["werder bremen"],
    "wolfsburg": ["wolfsburg", "vfl wolfsburg"],
    "gladbach": ["borussia monchengladbach", "monchengladbach"],
    "unionberlin": ["union berlin"],
    "augsburg": ["augsburg", "fc augsburg"],
    "mainz": ["mainz 05", "fsv mainz 05"],
    "heidenheim": ["fc heidenheim", "heidenheim"],
    "stpauli": ["st pauli", "fc st pauli"],
    "bochum": ["vfl bochum", "bochum"],
    "kiel": ["holstein kiel"],
    "cologne": ["fc koln", "1 fc koln", "koln", "cologne"],
    "koln": ["fc koln", "1 fc koln", "koln"],
    "hamburg": ["hamburger sv", "hsv"],
    "hertha": ["hertha bsc", "hertha berlin"],
    "schalke": ["schalke 04", "fc schalke 04"],
    "dusseldorf": ["fortuna dusseldorf"],
    "hannover": ["hannover 96"],
    "karlsruhe": ["karlsruher sc", "karlsruhe"],
    "nurnberg": ["fc nurnberg", "1 fc nurnberg", "nurnberg"],
    "kaiserslautern": ["fc kaiserslautern", "1 fc kaiserslautern", "kaiserslautern"],
    "paderborn": ["sc paderborn", "paderborn"],
    "elversberg": ["sv elversberg", "elversberg"],
    "magdeburg": ["1 fc magdeburg", "magdeburg"],
    "furth": ["spvgg greuther furth", "greuther furth"],
    "darmstadt": ["sv darmstadt 98", "darmstadt 98", "sv darmstadt"],
    "braunschweig": ["eintracht braunschweig"],
    "munster": ["preussen munster"],
    "ulm": ["ssv ulm 1846 fussball", "ssv ulm", "ulm"],
    "regensburg": ["jahn", "jahn regensburg"],
    "psg": ["psg", "paris saint-germain", "paris sg"],
    "marseille": ["marseille", "olympique de marseille", "olympique marseille"],
    "monaco": ["as monaco", "monaco"],
    "lille": ["lille", "losc lille"],
    "lyon": ["olympique lyonnais", "lyon"],
    "nice": ["nice", "ogc nice"],
    "lens": ["rc lens", "lens"],
    "rennes": ["rennes", "stade rennais"],
    "brest": ["brest", "stade brestois"],
    "strasbourg": ["rc strasbourg alsace", "strasbourg"],
    "toulouse": ["toulouse", "toulouse fc"],
    "reims": ["stade de reims", "reims"],
    "nantes": ["nantes", "fc nantes"],
    "auxerre": ["auxerre", "aj auxerre"],
    "angers": ["angers", "angers sco"],
    "lehavre": ["le havre ac", "le havre"],
    "saintetienne": ["as saint-etienne", "saint-etienne"],
    "montpellier": ["montpellier", "montpellier hsc"],
    "lorient": ["lorient fc", "fc lorient", "lorient"],
    "parisfc": ["paris fc"],
    "metz": ["fc metz", "metz"],
    "dunkerque": ["dunkerque", "usl dunkerque"],
    "guingamp": ["ea guingamp", "guingamp"],
    "laval": ["stade lavallois", "laval"],
    "annecy": ["annecy", "fc annecy"],
    "bastia": ["sc bastia", "bastia"],
    "pau": ["pau fc"],
    "grenoble": ["grenoble foot 38", "grenoble"],
    "amiens": ["amiens sc", "amiens"],
    "rodez": ["rodez af", "rodez"],
    "clermont": ["clermont foot", "clermont"],
    "ajaccio": ["ac ajaccio", "ajaccio"],
    "caen": ["stade malherbe caen", "sm caen", "caen"],
    "redstar": ["red star fc", "red star"],
    "martigues": ["fc martigues", "martigues"],
    "lemans": ["le mans fc", "le mans"],
    "troyes": ["troyes", "estac troyes"],
    "benfica": ["benfica", "sl benfica"],
    "sporting": ["sporting cp", "sporting lisbon"],
    "porto": ["fc porto", "porto"],
    "braga": ["sc braga", "braga"],
    "guimaraes": ["vitoria de guimaraes", "vitoria sc", "vitoria guimaraes"],
    "famalicao": ["famalicao"],
    "moreirense": ["moreirense"],
    "santaclara": ["santa clara"],
    "estoril": ["estoril", "estoril praia"],
    "casapia": ["casa pia ac", "casa pia"],
    "casa_pia": ["casa pia ac", "casa pia"],
    "rioave": ["rio ave"],
    "arouca": ["arouca"],
    "gilvicente": ["gil vicente"],
    "nacional": ["nacional da madeira", "nacional", "cd nacional"],
    "boavista": ["boavista"],
    "farense": ["farense"],
    "estrela": ["estrela da amadora"],
    "avs": ["avs futebol sad", "avs", "avs futebol"],
    "tondela": ["tondela", "cd tondela"],
    "vizela": ["vizela", "fc vizela"],
    "alverca": ["alverca", "fc alverca"],
    "torreense": ["s c u torreense", "scu torreense", "torreense"],
    "chaves": ["grupo desportivo de chaves", "gd chaves", "chaves"],
    "leixoes": ["leixoes", "leixoes sc"],
    "maritimo": ["maritimo", "cs maritimo"],
    "penafiel": ["penafiel", "fc penafiel"],
    "leiria": ["uniao de leiria", "leiria"],
    "viseu": ["academico de viseu", "viseu"],
    "feirense": ["feirense", "cd feirense"],
    "pacos": ["pacos ferreira", "pacos de ferreira"],
    "portimonense": ["portimonense", "portimonense sc"],
    "mafra": ["mafra", "cd mafra"],
    "oliveirense": ["oliveirense", "ud oliveirense"],
    "felgueiras": ["felgueiras", "fc felgueiras"],
    "portob": ["fc porto b", "porto b", "fc porto", "porto"],
    "benficab": ["sl benfica b", "benfica b", "benfica", "sl benfica"],
    "ajax": ["ajax", "afc ajax"],
    "psv": ["psv", "psv eindhoven"],
    "feyenoord": ["feyenoord"],
    "clubbrugge": ["club brugge"],
    "anderlecht": ["anderlecht", "rsc anderlecht"],
    "celtic": ["celtic", "celtic fc"],
    "rangers": ["rangers", "rangers fc"],
    "galatasaray": ["galatasaray"],
    "fenerbahce": ["fenerbahce"],
    "besiktas": ["besiktas"],
    "olympiacos": ["olympiacos"],
    "panathinaikos": ["panathinaikos"],
    "salzburg": ["red bull salzburg", "rb salzburg", "salzburg"],
    "youngboys": ["young boys", "bsc young boys"],
    "shakhtar": ["shakhtar donetsk"],
    "dynamokyiv": ["dynamo kyiv"],
    "redstarbelgrade": ["crvena zvezda", "red star belgrade"],
    "dinamozagreb": ["dinamo zagreb"],
    "copenhagen": ["fc copenhagen", "copenhagen"],
    "slaviaprague": ["slavia prague", "slavia praha"],
    "spartaprague": ["sparta prague", "sparta praha"],
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


def norm_compact(text: str) -> str:
    return norm(text).replace(" ", "")


def fetch_bytes(url: str, timeout: int = 20, retries: int = 2) -> bytes:
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(0.35 * (attempt + 1))
    raise last_err


def fetch_html(url: str) -> str:
    raw = fetch_bytes(url)
    return raw.decode("utf-8", errors="replace")


def extract_clubs_from_index(index_path: Path):
    if not index_path.exists():
        return []
    text = index_path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"const CLUBS = (\[.*?\]);", text)
    if not m:
        return []
    return json.loads(m.group(1))


def pick_best_png_url(html_text: str, preferred_size: int = 256, page_url: str = "") -> str | None:
    """Cari URL PNG logo utama pada halaman klub/liga/turnamen football-logos.cc."""
    candidates = re.findall(
        r"""(?:href|src)=["']([^"']+\.png(?:\?[^"']*)?)["']""",
        html_text,
        flags=re.IGNORECASE,
    )
    filtered = []
    for u in candidates:
        low = u.lower()
        if any(bad in low for bad in ("1200x630", "favicon", "og-image", "banner", "shirt", "kit", "wallpaper", "flag", "preview", "screenshot")):
            continue
        full = urllib.parse.urljoin(page_url or BASE_URL, html_mod.unescape(u))
        filtered.append(full)

    if not filtered:
        return None

    size_order = [str(preferred_size), "256", "128", "512", "700", "64", "1500", "3000"]
    for sz in size_order:
        for u in filtered:
            if f"{sz}x{sz}" in u or f"/{sz}/" in u or f"-{sz}." in u or f"_{sz}." in u:
                return u
    return filtered[0]


def extract_collection_items(html_text: str, base_url: str):
    """Ekstrak pasangan (nama, href_halaman_klub, img_src) dari halaman koleksi football-logos.cc."""
    items = []
    for m in re.finditer(r"<a\b([^>]*)>(.*?)</a>", html_text, flags=re.IGNORECASE | re.DOTALL):
        attrs, inner = m.group(1), m.group(2)
        href_m = re.search(r"""href=["']([^"']+)["']""", attrs, flags=re.IGNORECASE)
        if not href_m:
            continue
        href = urllib.parse.urljoin(base_url, html_mod.unescape(href_m.group(1)))
        if not href.startswith(BASE_URL):
            continue
        low_href = href.lower()
        if any(bad in low_href for bad in ("/dls", "/wallpapers", "/kits", "/matches", "/map", "#", "?")):
            continue
        img_m = re.search(r"""<img\b[^>]*src=["']([^"']+)["'][^>]*>""", inner, flags=re.IGNORECASE)
        img_src = urllib.parse.urljoin(base_url, html_mod.unescape(img_m.group(1))) if img_m else None
        alt_m = re.search(r"""alt=["']([^"']+)["']""", inner, flags=re.IGNORECASE) if img_m else None
        text_clean = re.sub(r"<[^>]+>", " ", inner)
        text_clean = html_mod.unescape(re.sub(r"\s+", " ", text_clean)).strip()
        name = (alt_m.group(1).strip() if alt_m else "") or text_clean
        slug_part = href.rstrip("/").split("/")[-1]
        if name or slug_part:
            items.append({"name": name, "slug": slug_part, "href": href, "img": img_src})
    return items


def upgrade_img_size(img_url: str, preferred_size: int = 256) -> list[str]:
    urls = []
    if re.search(r"(64|128|256|512)x\1", img_url):
        upgraded = re.sub(r"(64|128|256|512)x\1", f"{preferred_size}x{preferred_size}", img_url)
        if upgraded != img_url:
            urls.append(upgraded)
    urls.append(img_url)
    return urls


def match_names_to_item(cand_names: list[str], items: list[dict]):
    cand_set = {c for c in cand_names if len(c) >= 2}
    best = None
    best_score = 0
    for it in items:
        n_name = norm(it["name"])
        c_name = norm_compact(it["name"])
        n_slug = norm(it["slug"])
        c_slug = norm_compact(it["slug"])
        for c in cand_set:
            if c == n_name or c == c_name or c == n_slug or c == c_slug:
                return it
            if len(c) >= 4 and (c in n_name or c in n_slug):
                score = len(c)
                if score > best_score:
                    best_score = score
                    best = it
    return best


def match_club_to_item(club: dict, items: list[dict]):
    cid = club["id"]
    candidates = []
    for alias in CLUB_ALIASES.get(cid, []):
        candidates.append(norm(alias))
        candidates.append(norm_compact(alias))
    candidates.extend([norm(club["name"]), norm_compact(club["name"]), cid])

    stripped = re.sub(r"\b(fc|cf|sc|ac|as|ss|ssc|rc|rcd|sd|ud|cd|sl|gd|losc|osc|vfl|vfb|tsg|sv|fsv|bsc|afc|kv|rsc)\b", " ", norm(club["name"]))
    stripped = re.sub(r"\s+", " ", stripped).strip()
    if stripped:
        candidates.append(stripped)
        candidates.append(stripped.replace(" ", ""))

    # Prioritaskan alias eksplisit dulu jika ada kecocokan persis
    for alias in CLUB_ALIASES.get(cid, []):
        na = norm(alias)
        ca = norm_compact(alias)
        for it in items:
            if na in (norm(it["name"]), norm(it["slug"])) or ca in (norm_compact(it["name"]), norm_compact(it["slug"])):
                return it

    return match_names_to_item(candidates, items)


def download_file(urls: list[str], dest: Path, force: bool = False) -> bool:
    if dest.exists() and dest.stat().st_size > 100 and not force:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    for url in urls:
        try:
            data = fetch_bytes(url)
            if len(data) > 100 and (data[:4] == b"\x89PNG" or b"<svg" in data[:300].lower()):
                dest.write_bytes(data)
                return True
        except Exception:
            continue
    return False


def download_from_item(item: dict, dest: Path, preferred_size: int, force: bool) -> bool:
    candidate_urls = []
    if item.get("img") and "1200x630" not in item["img"]:
        candidate_urls.extend(upgrade_img_size(item["img"], preferred_size))
    if candidate_urls and download_file(candidate_urls, dest, force):
        return True
    try:
        c_html = fetch_html(item["href"])
        best_png = pick_best_png_url(c_html, preferred_size, item["href"])
        if best_png:
            return download_file([best_png], dest, force)
    except Exception:
        pass
    return False


def main():
    parser = argparse.ArgumentParser(description="ArtBola v26 Auto Logo Downloader (football-logos.cc)")
    parser.add_argument("--force", action="store_true", help="Timpa ulang file logo yang sudah ada")
    parser.add_argument("--size", type=int, default=256, choices=[64, 128, 256, 512], help="Resolusi PNG target (default: 256)")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    logos_dir = root / "logos"
    liga_dir = logos_dir / "liga"
    turnamen_dir = logos_dir / "turnamen"
    logos_dir.mkdir(parents=True, exist_ok=True)
    liga_dir.mkdir(parents=True, exist_ok=True)
    turnamen_dir.mkdir(parents=True, exist_ok=True)

    clubs = extract_clubs_from_index(root / "index.html")
    if not clubs:
        print("[ERROR] index.html tidak ditemukan atau data CLUBS kosong.")
        sys.exit(1)

    print(f"=== ArtBola v26 — Auto Logo Downloader ({len(clubs)} Klub + Liga + Turnamen) ===")
    print(f"Sumber: {BASE_URL} | Resolusi target: {args.size}x{args.size} PNG\n")

    ok_leagues = 0
    ok_tournaments = 0
    ok_clubs = 0
    failed_clubs = []
    club_items_by_country = {}
    all_items = []

    # 1. Unduh Logo Liga
    print("[1/3] Mengunduh logo 12 liga...")
    for path_slug, liga_slug, liga_name in LEAGUE_PAGES:
        url = f"{BASE_URL}/{path_slug}/"
        try:
            html_text = fetch_html(url)
            png_url = pick_best_png_url(html_text, args.size, url)
            if png_url and download_file([png_url], liga_dir / f"{liga_slug}.png", args.force):
                ok_leagues += 1
                print(f"  [OK] Liga: {liga_name} -> logos/liga/{liga_slug}.png")
            else:
                print(f"  [MISS] Liga: {liga_name}")
            items = extract_collection_items(html_text, url)
            country_key = path_slug.split("/")[0]
            club_items_by_country.setdefault(country_key, []).extend(items)
            all_items.extend(items)
            time.sleep(0.10)
        except Exception as e:
            print(f"  [ERR] Gagal akses {url}: {e}")

    # 2. Pindai Halaman Negara Utama + Negara UEFA + Turnamen
    print("\n[2/3] Memindai direktori lengkap negara & mengunduh logo turnamen...")
    for path_slug, country_key in MAIN_COUNTRY_PAGES + COUNTRY_PAGES:
        url = f"{BASE_URL}/{path_slug}/"
        try:
            html_text = fetch_html(url)
            items = extract_collection_items(html_text, url)
            club_items_by_country.setdefault(country_key, []).extend(items)
            all_items.extend(items)
            time.sleep(0.10)
        except Exception as e:
            print(f"  [ERR] Gagal akses {url}: {e}")

    try:
        t_html = fetch_html(f"{BASE_URL}/tournaments/")
        all_items.extend(extract_collection_items(t_html, f"{BASE_URL}/tournaments/"))
    except Exception:
        pass

    for t_slug, t_name, t_aliases, fallback_path in TOURNAMENT_TARGETS:
        dest = turnamen_dir / f"{t_slug}.png"
        if dest.exists() and dest.stat().st_size > 100 and not args.force:
            ok_tournaments += 1
            print(f"  [OK] Turnamen: {t_name} -> logos/turnamen/{t_slug}.png")
            continue

        cands = [norm(a) for a in t_aliases] + [norm_compact(a) for a in t_aliases]
        item = match_names_to_item(cands, all_items)
        success = False
        if item:
            success = download_from_item(item, dest, args.size, args.force)
        if not success:
            try:
                url = f"{BASE_URL}/{fallback_path}/"
                html_text = fetch_html(url)
                png_url = pick_best_png_url(html_text, args.size, url)
                if png_url:
                    success = download_file([png_url], dest, args.force)
            except Exception:
                success = False

        if success:
            ok_tournaments += 1
            print(f"  [OK] Turnamen: {t_name} -> logos/turnamen/{t_slug}.png")
        else:
            print(f"  [MISS] Turnamen: {t_name}")
        time.sleep(0.10)

    # 3. Unduh Semua 255 Logo Klub
    print(f"\n[3/3] Mengunduh logo {len(clubs)} klub...")
    for idx, club in enumerate(clubs, 1):
        cid = club["id"]
        dest = logos_dir / f"{cid}.png"
        if dest.exists() and dest.stat().st_size > 100 and not args.force:
            ok_clubs += 1
            continue

        pool = club_items_by_country.get(club["country"], [])
        item = match_club_to_item(club, pool)
        success = False
        if item:
            success = download_from_item(item, dest, args.size, args.force)
        if not success and cid in DIRECT_CLUB_URLS:
            success = download_from_item({"href": DIRECT_CLUB_URLS[cid], "img": None}, dest, args.size, args.force)
        if not success:
            c_slug = "czech-republic" if club["country"] == "czechia" else club["country"]
            for alias in CLUB_ALIASES.get(cid, []) + [club["name"]]:
                a_slug = norm(alias).replace(" ", "-")
                if not a_slug:
                    continue
                if download_from_item({"href": f"{BASE_URL}/{c_slug}/{a_slug}/", "img": None}, dest, args.size, args.force):
                    success = True
                    break

        if success:
            ok_clubs += 1
            print(f"  [{idx}/{len(clubs)}] OK: {club['name']} ({cid}.png)")
        else:
            failed_clubs.append(f"{club['name']} ({cid})")
            print(f"  [{idx}/{len(clubs)}] MISS: {club['name']} ({cid})")

    print("\n=== SELESAI ===")
    print(f"Klub berhasil    : {ok_clubs}/{len(clubs)}")
    print(f"Liga berhasil    : {ok_leagues}/{len(LEAGUE_PAGES)}")
    print(f"Turnamen berhasil: {ok_tournaments}/{len(TOURNAMENT_TARGETS)}")
    if failed_clubs:
        print(f"Belum ketemu ({len(failed_clubs)}): {', '.join(failed_clubs)}")
    print("\nBuka index.html di browser — semua logo otomatis tampil!")


if __name__ == "__main__":
    main()
