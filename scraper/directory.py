"""Directory of organisations: whole-organisation contact and donation pages, built up a little every day.

Two kinds:
- rescue:  groups and shelters whose dogs are on the roster today, and the rescue groups in scraper/orgs.txt
- welfare: animal-protection organisations that are still active and were founded at least 5 years ago:
           those in Wikidata (instance of "animal welfare organization", Q1487973, or a subclass of it,
           with an official website, a founding date and no end date), plus scraper/directory_seed.txt

Every organisation's own website is opened every day, so "active" is always today's answer. A site counts as
active when it opens and shows a date within the last year; for a group whose dogs we read from its own site,
a dog posted there within the last year also counts. The contact page, donation page, e-mail addresses and
phone numbers that the organisation publishes on its own site are saved. Nothing about people.
Corrections looked up by hand (donation page, e-mail, country) are in scraper/directory_fixes.txt.

Runs after run.py on the GitHub runner. No AI service. Output: site/data/directory.json
"""
import datetime as dt
import email.utils
import glob
import json
import os
import queue
import re
import sys
import threading
import time
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402
from scraper.sources.orgs import WALL, newest_date  # noqa: E402

SITE = os.environ.get("SITE_DIR", "site")
OUT = os.path.join(SITE, "data", "directory.json")
HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_PER_DAY = int(os.environ.get("DIRECTORY_CHECKS", "600"))  # all of them: "active" is decided every day
RECHECK_DAYS = 0  # every site not yet opened today
CHECK_VERSION = 4  # raise when the way a site is read changes: every site is then opened again the same day
TIME_LIMIT = 25 * 60  # seconds for opening sites; the step stops at 40 minutes and the file must still be written
GRACE = 180  # seconds to let the sites already being opened finish
WORKERS = 8  # sites opened side by side; each organisation's own pages are still opened one after another
MIN_YEARS = 5
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
WIKIDATA = "https://query.wikidata.org/sparql"
# three small queries (one big query with all three times out)
PICK = {
    "welfare class": "?org wdt:P31/wdt:P279* wd:Q1487973 .",
    "other class": '?org wdt:P31 ?cls . ?cls rdfs:label ?cl . '
                   'FILTER(?cl IN ("animal rights organization"@en, "animal shelter"@en, "animal rescue group"@en))',
    "field of work": '?org wdt:P101 ?field . ?field rdfs:label ?fl . '
                     'FILTER(?fl IN ("animal welfare"@en, "animal rights"@en, "animal protection"@en))',
}
QUERY = """
SELECT DISTINCT ?org ?orgLabel ?orgDescription ?site ?inception ?iso ?official WHERE {
  %s
  ?org wdt:P856 ?site ;
       wdt:P571 ?inception .
  FILTER NOT EXISTS { ?org wdt:P576 ?ended }
  OPTIONAL { ?org wdt:P17 ?country . ?country wdt:P297 ?iso }
  OPTIONAL { ?org wdt:P1448 ?official }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "mul,en,zh-hant,zh,ja,de,fr,es,it,pl". }
}
"""
# words on links: contact page / donation page (many languages)
CONTACT = re.compile(r"contact|kontakt|contacto|contatto|contato|nous[- ]contacter|聯絡|联系|聯繫|お問い合わせ|問い合わせ|연락", re.I)
# how strongly a link says "give money"; volunteering-time, goods-only and log-in pages are not donation pages
DONATE_STRONG = re.compile(r"donat|spende|spenden|faire[- ]un[- ]don|\bdons?\b|donar|donazione|doneer|doneren|lahjoit|"
                           r"darowizn|wpłać|darovat|donacij|bağış|пожертв|δωρε|捐款|捐助|捐贈|捐献|捐獻|寄付|募金|후원하기|"
                           r"정기후원|일시후원|기부|gift aid|make a gift|give now|give monthly|donaci|donera|\bdoner\b|"
                           r"gi en (?:penge)?gave|ge en gåva|annetus|toeta|daruj|príspev|prispev|doniraj|donir|adomány|"
                           r"донат|пожертв|фінансов|допомогти фінансово|steun ons|help ons|doneer nu", re.I)
DONATE_WEAK = re.compile(r"support[- ]us|support our|støtt|stott|bidra|unterstütz|soutenir|sostieni|apoya|wesprzyj|"
                         r"στηρίξ|贊助|赞助|助養|助养|후원|give|help us|contribut|steun|podpor|támogat|підтрим|"
                         r"soutenez|aiutaci|gåva|\bgave\b", re.I)
DONATE_SIDE = re.compile(r"stock|legacy|bequest|planned[- ]giv|in your will|tribute|memorial|in[- ]memory|catalog|"
                         r"vehicle|car[- ]donation|crypto|matching|corporate|workplace|employer|wish ?list|amazon|"
                         r"\bdaf\b|donor[- ]advised", re.I)
NOT_DONATE = re.compile(r"dons?[- ]de[- ]temps|zeitspende|volunteer|bénévol|vrijwillig|ehrenamt|voluntar|"
                        r"查詢|紀錄|记录|receipt|easyfundraising|"
                        r"dons?[- ]mat[ée]riels?|sachspende|login|log-in|sign[- ]in|로그인|회원가입|member|donald|london|"
                        r"dondurma|donor[- ]wall|shop|store", re.I)
DONATE = re.compile(r"donat|donate|give|spende|spenden|faire[- ]un[- ]don|\bdon\b|dona|donar|donazione|wesprzyj|wpłać|"
                    r"捐款|捐助|捐贈|捐献|捐獻|贊助|赞助|寄付|募金|후원|기부", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
# only organisations that work with dogs: dogs by name, or general companion-animal groups (SPCA, humane
# society, shelters); groups only for wildlife, horses, cats, farm or sea animals are left out
DOGS = re.compile(r"dog|canine|puppy|hund|chien|perro|cane\b|cani\b|pies|psy|犬|狗|spca|humane|shelter|rescue|"
                  r"tierheim|tierschutz|refuge|spa\b|protectora|rifugio|canile|schronisko|動物之家|愛護動物|保護動物|"
                  r"companion animal|stray|street animal|pet|sanctuary|adopt|sin hogar|protectrice des animaux|croix bleue|"
                  r"best friends|seconde ?chance", re.I)
NOT_DOGS = re.compile(r"wildlife|bird|avian|reptile|primate|monkey|ape|horse|equine|donkey|pony|marine|whale|dolphin|"
                      r"elephant|bear|bat\b|insect|bee\b|fish|shrimp|farm animal|farming|livestock|poultry|chicken|vegan|"
                      r"cat\b|cats\b|feline|katze|chat\b|gato", re.I)


def about_dogs(text):
    return bool(DOGS.search(text)) and not (NOT_DOGS.search(text) and not re.search(r"dog|hund|chien|perro|犬|狗", text, re.I))


SINGLE_ORG = ("spca_tw", "cawia", "doghome", "thara", "artt", "soidog", "battersea", "montgomery", "rescueme", "cuddly",
              "gunma", "ark", "kara", "peacewanko", "tierheim_muenchen", "tierheim_hamburg", "veeweyde", "spa_lyon",
              "bardot", "napaluchu", "krakow", "wroclaw", "poznan", "anaa", "tierheim_bremen", "tierschutz_austria",
              "sanscollier", "utrecht", "hundstallet", "dyrenes", "malaga", "chibawan", "gyeonggi", "rex", "save_the_dogs",
              "zaragoza", "kingcounty", "koeln_zollstock", "tierheim_karlsruhe", "tirol", "salzburg", "berner_tierschutz", "manytears", "hope_rescue",
              "birmingham_dogs", "edch", "woodgreen", "austin_pets", "toronto_humane", "calgary_humane", "sydney_dch", "lost_dogs_home", "milagros",
              "cat_kumamoto", "kumamoto_city", "hiroshima_pref", "hiroshima_city", "cat_okinawa", "cat_asahikawa", "sacramento", "ventura", "multnomah",
              "toronto_city", "cardiff", "calgary_city", "kochi", "dundee", "dresden", "dortmund", "tierquartier",
              "blacktown", "campbelltown", "qprc", "griffith", "nambucca", "armidale")  # adopteereendier, secondechance and omusubi list many shelters or groups
SITE_OF = {"montgomery": "https://www.montgomerycountymd.gov/animal-services-adoption-center/",
           "gunma": "https://www.pref.gunma.jp/soshiki/86/",
           "bardot": "https://www.fondationbrigittebardot.fr/",  # the dogs are on its adoption site
           "kumamoto_city": "https://www.city.kumamoto.jp/doubutuaigo/",
           "hiroshima_pref": "https://www.pref.hiroshima.lg.jp/site/apc/",
           "hiroshima_city": "https://www.city.hiroshima.lg.jp/living/pet-doubutsu/",
           "sacramento": "https://animalcare.saccounty.gov/",  # these three: the animals are on 24PetConnect
           "ventura": "https://animalservices.venturacounty.gov/",
           "toronto_city": "https://www.toronto.ca/community-people/animals-pets/",
           "calgary_city": "https://www.calgary.ca/pets/adoption.html",
           "dresden": "https://www.dresden.de/de/rathaus/aemter-und-einrichtungen/unternehmen/tierheim.php",
           "peacewanko": "https://wanko.peace-winds.org/",
           "save_the_dogs": "https://www.savethedogs.eu/en/"}  # the dogs are on its adoption site  # the dogs come from a data portal


def slug(url):
    return re.sub(r"[^a-z0-9]+", "-", urlparse(url).netloc.lower().removeprefix("www.")).strip("-")


def load():
    try:
        return {d["id"]: d for d in json.load(open(OUT, encoding="utf-8"))}
    except (OSError, ValueError):
        return {}


def add(db, entry, moved=False):
    """Add a new organisation or refresh the facts that came with it; checks already done are kept."""
    old = db.get(entry["id"])
    if old:
        for k in ("name", "cc", "founded", "wikidata", "kind", "phones_given", "note", "emails_given", "email_source",
                  "source"):
            if entry.get(k) and not old.get(k):
                old[k] = entry[k]
        if moved and entry.get("site") and entry["site"] != old.get("site"):  # the group moved its website
            old.update(site=entry["site"], checked="")
        old["listed_today"] = entry.get("listed_today", False)
        return
    entry.setdefault("first", TODAY.isoformat())
    db[entry["id"]] = entry


def from_roster(db):
    """Rescue units: the organisations whose dogs are on the roster today."""
    for k in list(db):
        db[k]["listed_today"] = False
    try:
        summary = json.load(open(os.path.join(SITE, "data", "summary.json"), encoding="utf-8"))
    except (OSError, ValueError):
        summary = {"sources": []}
    for s in summary.get("sources", []):
        if s["id"] in SINGLE_ORG and s.get("ok") and s.get("url"):
            site = SITE_OF.get(s["id"]) or "{0.scheme}://{0.netloc}/".format(urlparse(s["url"]))
            add(db, {"id": "rescue-" + slug(site), "kind": "rescue", "name": re.sub(r"（.*?）", "", s["name"]).strip(),
                     "cc": (s.get("countries") or [""])[0], "site": site, "listed_today": True, "source": s["id"]},
                moved=True)
    # Taiwan's public shelters: name, phone and address come with the government open data
    seen = set()
    for path in glob.glob(os.path.join(SITE, "data", "c", "TW-*.json")):
        for r in json.load(open(path, encoding="utf-8")):
            if r.get("src") != "taiwan_moa" or not r.get("org") or r["org"] in seen:
                continue
            seen.add(r["org"])
            phone = re.findall(r"0\d{1,2}-?\d{6,8}(?:\s*(?:分機|#)\s*\d+)?", r.get("contact") or "")
            add(db, {"id": "rescue-tw-" + re.sub(r"\W+", "", r["org"]), "kind": "rescue", "name": r["org"], "cc": "TW",
                     "site": "", "phones_given": phone[:2], "listed_today": True,
                     "note": "公立收容所（資料來自農業部開放資料）", "active": True, "active_why": "名冊上今天有這個單位的狗"})
    for line in open(os.path.join(HERE, "orgs.txt"), encoding="utf-8"):
        if line.strip() and not line.lstrip().startswith("#"):
            cc, _kind, name, url, _note = [x.strip() for x in line.split("|", 4)]
            add(db, {"id": "rescue-" + slug(url), "kind": "rescue", "name": name, "cc": cc, "site": url})


def source_counts():
    """Dogs read today from each source, split into the adoption list and the help list."""
    try:
        summary = json.load(open(os.path.join(SITE, "data", "summary.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    today = summary.get("date") or TODAY.isoformat()
    out = {}
    for s in summary.get("sources", []):
        if not s.get("ok") or s.get("read") != today or (s.get("spot_check") or {}).get("passed") is False:
            continue
        n, h = int(s.get("count") or 0), int(s.get("help_count") or 0)
        if s.get("list") == "help":
            n, h = 0, n
        out[s["id"]] = {"adopt": max(n - h, 0), "help": h}
    return out


def own_site_dates():
    """For groups whose dogs we read from their own website: the newest posting date seen there today."""
    try:
        summary = json.load(open(os.path.join(SITE, "data", "summary.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    today = summary.get("date") or TODAY.isoformat()
    ok = {s["id"] for s in summary.get("sources", []) if s.get("ok") and s.get("read") == today}
    newest = {}
    paths = glob.glob(os.path.join(SITE, "data", "c", "*.json")) + [os.path.join(SITE, "data", "help.json")]
    for path in paths:
        try:
            rows = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for r in rows:
            src, since = r.get("src"), (r.get("since") or "")
            if src not in SINGLE_ORG or src not in ok or r.get("checked") != today or not since[:4].isdigit():
                continue
            day = since[:10] if len(since) >= 10 else f"{since[:4]}-01-01"  # a year only: the first day of it
            if day <= today and day > newest.get(src, ""):
                newest[src] = day
    return newest


def apply_fixes(db):
    """Facts looked up by hand on the organisation's own pages (scraper/directory_fixes.txt)."""
    by_host = {}
    for d in db.values():
        if d.get("site"):
            by_host.setdefault(urlparse(d["site"]).netloc.lower().removeprefix("www."), []).append(d)
    for line in open(os.path.join(HERE, "directory_fixes.txt"), encoding="utf-8"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        who, field, value, where = [x.strip() for x in line.split("|", 3)]
        targets = [db[who]] if who in db else by_host.get(who.lower().removeprefix("www."), [])
        if field == "remove":  # the owner decided this is not an organisation to list
            for d in targets:
                db.pop(d["id"], None)
            continue
        for d in targets:
            fx = d.setdefault("fixed", {})
            fx[field] = where
            if field == "donate_page":
                d["donate_page"] = d["donate_fixed"] = value
            elif field == "email":
                d["emails"] = [value.lower()] + [x for x in d.get("emails") or [] if x != value.lower()][:2]
            elif field == "contact_page":
                d["contact_page"] = d["contact_fixed"] = value
            elif field in ("cc", "name"):
                d[field] = value


def merge_duplicates(db):
    """One entry per organisation: the same website, or the same Wikidata item, is one organisation.
    The entry whose dogs are on the roster (rescue) is kept; the other's site is listed under also_sites."""
    def rank(d):
        return (d["kind"] != "rescue", not d.get("source"), not d.get("active"), not d.get("donate_page"), d["id"])
    groups = {}
    for d in db.values():
        if d.get("site"):
            groups.setdefault("h:" + urlparse(d["site"]).netloc.lower().removeprefix("www."), []).append(d["id"])
        if d.get("wikidata"):
            groups.setdefault("w:" + d["wikidata"], []).append(d["id"])
    for ids in groups.values():
        ids = [i for i in dict.fromkeys(ids) if i in db]
        if len(ids) < 2:
            continue
        keep, *rest = sorted((db[i] for i in ids), key=rank)
        for d in rest:
            for k in ("founded", "wikidata", "donate_page", "contact_page"):
                if d.get(k) and not keep.get(k):
                    keep[k] = d[k]
            keep["emails"] = list(dict.fromkeys((keep.get("emails") or []) + (d.get("emails") or [])))[:3]
            if d.get("site") and d["site"] != keep.get("site"):
                keep["also_sites"] = sorted(set(keep.get("also_sites", [])) | {d["site"]})
            keep["same_as"] = sorted(set(keep.get("same_as", [])) | {d["id"]})
            del db[d["id"]]


def from_contacts(db):
    """Rescue groups whose contact e-mail was looked up by hand (scraper/directory_contacts.txt). They count as
    running, and the e-mail is shown, only after their own site passes the one-year check and shows that address."""
    for line in open(os.path.join(HERE, "directory_contacts.txt"), encoding="utf-8"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, cc, name, url, mail, where = [x.strip() for x in line.split("|", 5)]
        key = slug(url) if url else re.sub(r"\W+", "", name.lower())
        add(db, {"id": f"{kind}-{key}", "kind": kind, "name": name, "cc": cc, "site": url,
                 "emails_given": [mail.lower()], "email_source": where})


def from_seed(db):
    path = os.path.join(HERE, "directory_seed.txt")
    for line in open(path, encoding="utf-8"):
        if line.strip() and not line.lstrip().startswith("#"):
            kind, cc, name, url, founded = [x.strip() for x in line.split("|", 4)]
            add(db, {"id": f"{kind}-" + slug(url), "kind": kind, "name": name, "cc": cc, "site": url,
                     "founded": int(founded) if founded.isdigit() else None})


def from_wikidata(f, db):
    rows, failed = [], []
    for label, part in PICK.items():
        try:
            r = f.s.get(WIKIDATA, params={"query": QUERY % part, "format": "json"}, timeout=90,
                        headers={"Accept": "application/sparql-results+json"})
            r.raise_for_status()
            rows += r.json()["results"]["bindings"]
            time.sleep(2)
        except Exception as e:
            failed.append(f"{label}: {type(e).__name__}")
    if failed:
        print(f"wikidata: some queries failed: {failed}", flush=True)
    n, keep = 0, set()
    for b in rows:
        year = int(b["inception"]["value"][:4]) if re.match(r"\d{4}", b["inception"]["value"]) else None
        if not year or year > TODAY.year - MIN_YEARS:
            continue  # founded less than 5 years ago, or the year is unknown
        site = b["site"]["value"]
        if not site.startswith("http"):
            continue
        name = (b.get("official") or b.get("orgLabel") or {}).get("value", "")
        if not name or re.fullmatch(r"Q\d+", name):
            continue
        words = " ".join(x.get("value", "") for x in (b.get("orgLabel") or {}, b.get("official") or {},
                                                        b.get("orgDescription") or {}, b["site"]))
        if not about_dogs(words):
            continue
        add(db, {"id": "welfare-" + slug(site), "kind": "welfare", "name": name, "site": site,
                 "cc": (b.get("iso") or {}).get("value", ""), "founded": year, "about": words[:300],
                 "wikidata": b["org"]["value"].rsplit("/", 1)[-1]})
        keep.add("welfare-" + slug(site))
        n += 1
    if not failed:
        for k in [k for k, d in db.items() if d.get("wikidata") and k not in keep]:
            del db[k]  # no longer in Wikidata's answer
    return n


def cf_email(hexstr):
    """Decode an address shown with Cloudflare's e-mail protection (data-cfemail): visitors see the plain address."""
    try:
        b = bytes.fromhex(hexstr)
        return "".join(chr(c ^ b[0]) for c in b[1:]).lower()
    except ValueError:
        return ""


def hidden_emails(soup, html_text):
    """Addresses that a visitor's browser shows but that are written in a hidden form in the page:
    Cloudflare (data-cfemail) and Joomla (joomla-hidden-mail in Joomla 4+, 'addy' script in Joomla 3)."""
    import base64
    import html as htmlmod
    found = []
    for el in soup.select("[data-cfemail]"):
        found.append(cf_email(el.get("data-cfemail", "")))
    for el in soup.find_all("joomla-hidden-mail"):
        try:
            found.append((base64.b64decode(el.get("first", "")).decode() + "@" +
                          base64.b64decode(el.get("last", "")).decode()).lower())
        except (ValueError, UnicodeDecodeError):
            pass
    for name in set(re.findall(r"var (addy[0-9a-f]+)\s*=", html_text)):
        parts = re.findall(r"(?:var\s+)?%s\s*=\s*((?:'[^']*'|[^;'])+);" % name, html_text)
        joined = "".join("".join(re.findall(r"'([^']*)'", p)) for p in parts)
        found.append(htmlmod.unescape(joined).lower())
    return [e for e in dict.fromkeys(found) if EMAIL.fullmatch(e)]


def find_links(html_text, base):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_text, "lxml")
    contact = donate = ""
    best = 0
    emails, phones = [], []
    host = urlparse(base).netloc.removeprefix("www.")
    here = base.split("#")[0].rstrip("/")
    emails += hidden_emails(soup, html_text)
    for a in soup.find_all("a", href=True):
        if "/cdn-cgi/l/email-protection#" in a["href"]:
            e = cf_email(a["href"].split("#", 1)[1])
            if EMAIL.fullmatch(e) and e not in emails:
                emails.append(e)
            continue
        href = a["href"].strip()
        words = " ".join([a.get_text(" ", strip=True), href, a.get("title", "") or "", a.get("aria-label", "") or ""])
        if href.lower().startswith("mailto:"):
            m = EMAIL.search(href)
            if m and m.group(0).lower() not in emails:
                emails.append(m.group(0).lower())
            continue
        if href.lower().startswith("tel:"):
            p = re.sub(r"[^\d+]", "", href[4:])
            if len(p) >= 7 and p not in phones:
                phones.append(p)
            continue
        url = urljoin(base, href)
        if not url.startswith("http"):
            continue
        same = urlparse(url).netloc.removeprefix("www.").endswith(host)
        if not contact and same and CONTACT.search(words):
            contact = url
        if url.split("#")[0].rstrip("/") == here or NOT_DONATE.search(words):
            continue  # the same page with a #part, or a page for time, goods or logging in
        score = 2 if DONATE_STRONG.search(words) else 1 if (DONATE_WEAK.search(words) or DONATE.search(words)) else 0
        if score and same:
            score += 0.5  # the organisation's own page before an outside payment form
        if score and DONATE_SIDE.search(words):
            score -= 1.5  # a side way of giving (shares, wills, gift catalogue...) only if there is nothing else
        url = url.split("#")[0]
        if score > best:
            donate, best = url, score
    for m in EMAIL.finditer(soup.get_text(" ")):
        e = m.group(0).lower()
        if e not in emails and not e.endswith((".png", ".jpg", ".webp")):
            emails.append(e)
    emails = [e for e in emails if own_mail(e, host)]  # not the addresses of other bodies named on the page
    return contact, donate, emails[:3], phones[:2], soup.get_text(" ")


FREE_MAIL = re.compile(r"^(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|msn|icloud|me|aol|gmx|web|orange|free|"
                       r"wanadoo|laposte|sfr|libero|alice|tiscali|virgilio|t-online|freenet|seznam|wp|o2|onet|interia|"
                       r"naver|daum|hanmail|nate|qq|163|126|sina|proton|protonmail|yandex|mail|ms\d+\.hinet|hinet|"
                       r"pchome|seed|kimo|bigpond|optusnet|shaw|rogers|comcast|verizon|att|sbcglobal|btinternet|"
                       r"sky|talktalk|virginmedia|ntlworld|telenet|skynet|ziggo|kpnmail|planet|xs4all|bluewin|"
                       r"hispeed|chello|tele2|online|abv|yahoo\.co|yahoo\.com)\.", re.I)
GENERIC_LABEL = {"www", "org", "com", "net", "gov", "edu", "int", "ngo", "mil", "info", "biz", "asso", "mail", "web"}


def own_mail(e, host):
    """The organisation's own mailbox: on its own web domain, or on a common free mail service."""
    dom = e.split("@", 1)[1].lower()
    if FREE_MAIL.match(dom):
        return True
    words = lambda h: {x for x in h.lower().split(".") if len(x) > 2 and x not in GENERIC_LABEL}  # noqa: E731
    h = host.lower().removeprefix("www.")
    return dom == h or dom.endswith("." + h) or h.endswith("." + dom) or bool(words(dom) & words(h))


LOGIN = re.compile(r"log ?in|sign ?in|로그인|ログイン|登入|登录|anmelden|connexion|iniciar sesi", re.I)


def open_donate(f, d):
    """Open the donation page itself today: a page that does not open is not put in a donation box."""
    page = d.get("donate_page") or ""
    d.update(donate_ok=False, donate_checked=TODAY.isoformat())
    if not page:
        d["donate_why"] = "找不到捐款頁"
        return
    try:
        r = f.get(page, timeout=30, retries=1)
    except PermissionError:
        d["donate_why"] = "捐款頁所在的網站不允許程式打開，無法確認"
        return
    except Exception as e:
        d["donate_why"] = f"捐款頁打不開（{type(e).__name__}）"
        return
    title = re.search(r"<title[^>]*>(.*?)</title>", r.text[:20000], re.S | re.I)
    title = title.group(1).strip() if title else ""
    if r.status_code != 200:
        d["donate_why"] = f"捐款頁打不開（{r.status_code}）"
    elif WALL.search(title):
        d["donate_why"] = "捐款頁需要通過防機器人檢查，無法確認"
    elif LOGIN.search(title) or LOGIN.search(urlparse(r.url).path):
        d["donate_why"] = "捐款頁是登入頁"
    else:
        d.update(donate_ok=True, donate_why=f"今天打得開（{title[:60]}）" if title else "今天打得開")


def check(f, d):
    """Open the organisation's own site: still active? contact and donation pages?"""
    d["checked"], d["check_version"] = TODAY.isoformat(), CHECK_VERSION
    try:
        r = f.get(d["site"], timeout=45, retries=1)
    except Exception as e:
        d.update(active=False, active_why=f"網站打不開（{type(e).__name__}）")
        return
    title = re.search(r"<title[^>]*>(.*?)</title>", r.text[:20000], re.S | re.I)
    if r.status_code != 200 or WALL.search(title.group(1) if title else ""):
        d.update(active=False, active_why=f"網站打不開或需要通過防機器人檢查（{r.status_code}）")
        return
    contact, donate, emails, phones, text = find_links(r.text, r.url)
    contact = d.get("contact_fixed") or contact  # the right contact page, when the site's first link is a general one
    given = d.get("emails_given") or []
    host = urlparse(r.url).netloc.removeprefix("www.")
    extra = [contact]
    if not emails:  # e-mail is often only on the imprint, about or donation page
        soup_links = re.findall(r'href="([^"#]+)"', r.text)
        for h in soup_links:
            u = urljoin(r.url, h)
            if urlparse(u).netloc.removeprefix("www.").endswith(host) and re.search(
                    r"impressum|imprint|about|uber-uns|ueber-uns|chi-siamo|qui-sommes|over-ons|quienes|o-nas|關於|关于", u, re.I):
                extra.append(u)
                break
        if donate and urlparse(donate).netloc.removeprefix("www.").endswith(host):
            extra.append(donate)
    for page in [u for u in dict.fromkeys(extra) if u]:
        if emails and phones and all(g in emails for g in given):
            break
        try:
            c = f.get(page, timeout=30, retries=0)
            if c.status_code == 200:
                _, donate2, e2, p2, ctext = find_links(c.text, c.url)
                donate = donate or donate2
                emails = (emails + [x for x in e2 if x not in emails])[:3]
                phones = (phones + [x for x in p2 if x not in phones])[:2]
                text += " " + ctext
        except Exception:
            pass
    newest = newest_date(text, TODAY.isoformat())
    if not newest and r.headers.get("last-modified"):
        try:
            newest = email.utils.parsedate_to_datetime(r.headers["last-modified"]).date().isoformat()
        except Exception:
            pass
    year_ago = (TODAY - dt.timedelta(days=365)).isoformat()
    if not newest or newest < year_ago:  # no recent full date: a copyright line with this or last year also counts
        years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)[^0-9\n]{0,40}?(?:\d{4}\s*[-–]\s*)?(20\d\d)", text, re.I)]
        if years and max(years) >= TODAY.year - 1:
            newest = max(newest or "", f"{max(years)}-01-01")
            if newest < year_ago:
                newest = f"{TODAY.year - 1}-12-31" if max(years) == TODAY.year - 1 else newest
    # a hand-checked address is shown only when the group's own site shows it today
    confirmed = [g for g in given if g in emails]
    emails = (confirmed + [x for x in emails if x not in confirmed])[:3]
    d["emails_unconfirmed"] = [g for g in given if g not in confirmed]
    donate = d.get("donate_fixed") or donate  # a donation page checked by hand comes first
    d.update(contact_page=contact, donate_page=donate, emails=emails, phones=phones or d.get("phones_given", []),
             site=r.url, last_date_seen=newest)
    open_donate(f, d)
    if newest and newest >= year_ago:
        d.update(active=True, active_why=f"網站上看得到一年內的日期或版權年份（{newest[:4] if newest.endswith('-01-01') or newest.endswith('-12-31') else newest}）")
    else:
        d.update(active=False, active_why=f"一年內沒有看到更新（最新日期 {newest or '找不到'}）")


def check_all(todo, t0):
    """Open the sites side by side. Each result is kept only if it finished in time; an organisation still
    being opened when time is up keeps yesterday's facts, and is not in a donation box today."""
    jobs, results, lock, stop = queue.Queue(), {}, threading.Lock(), threading.Event()
    for d in todo:
        jobs.put(d)

    def worker():
        wf = Fetcher(delay=1.0)
        while not stop.is_set() and time.time() - t0 < TIME_LIMIT:
            try:
                d = jobs.get_nowait()
            except queue.Empty:
                return
            tmp = json.loads(json.dumps(d))
            try:
                check(wf, tmp)
            except Exception as e:  # one site must not stop the others
                tmp.update(checked=TODAY.isoformat(), check_version=CHECK_VERSION, active=False,
                           active_why=f"檢查網站時出錯（{type(e).__name__}）", donate_ok=False)
            with lock:
                if not stop.is_set():
                    results[d["id"]] = tmp

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(WORKERS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(max(0.0, t0 + TIME_LIMIT + GRACE - time.time()))
    with lock:
        stop.set()
        for d in todo:
            new = results.get(d["id"])
            if new is not None:
                d.clear()
                d.update(new)
    if len(results) < len(todo):
        print(f"directory: time is up; {len(todo) - len(results)} sites are opened first tomorrow", flush=True)
    return len(results)


def main():
    t0 = time.time()
    f = Fetcher(delay=1.0)
    db = load()
    from_roster(db)
    from_seed(db)
    from_contacts(db)
    try:
        n = from_wikidata(f, db)
        print(f"wikidata: {n} organisations founded {MIN_YEARS}+ years ago with a website", flush=True)
    except Exception as e:
        print(f"wikidata failed: {type(e).__name__}: {e}", flush=True)
    for k in [k for k, d in db.items() if d.get("wikidata")
              and not about_dogs(" ".join([d.get("name", ""), d.get("about", ""), d.get("site", "")]))]:
        del db[k]  # only organisations that work with dogs
    merge_duplicates(db)
    for d in db.values():  # counted as running before only because it had dogs today: hide and check its site again
        if d.get("site") and d.get("active_why") == "名冊上今天有這個單位的狗":
            d.update(active=False, active_why="等待重新確認網站", checked="")
    apply_fixes(db)  # before opening the sites too, so a hand-checked contact page is the one opened
    due_before = (TODAY - dt.timedelta(days=RECHECK_DAYS)).isoformat()
    for d in db.values():
        if d.get("active") is False and "一年內沒有看到更新" in (d.get("active_why") or "") and not d.get("rule2"):
            d["checked"], d["rule2"] = "", True  # check again with the copyright-year rule
    todo = [d for d in db.values() if d.get("site") and ((d.get("checked") or "") < due_before
                                                         or d.get("check_version") != CHECK_VERSION)]
    todo.sort(key=lambda d: (d.get("checked") or "", d["kind"] != "rescue", d["id"]))
    done = check_all(todo[:CHECK_PER_DAY], t0)
    year_ago = (TODAY - dt.timedelta(days=365)).isoformat()
    own = own_site_dates()
    counts = source_counts()
    for d in db.values():
        if not d.get("site"):  # Taiwan's public shelters: no site of their own; the government data is the proof
            ok = bool(d.get("listed_today"))
            d.update(active=ok, active_why="政府開放資料今天有這個收容所的狗" if ok else "今天的政府開放資料裡沒有這個收容所")
        elif not d.get("active") and own.get(d.get("source"), "") >= year_ago:
            # its own website lists dogs today, the newest posted within the last year: that is an update on its site
            d.update(active=True, active_why=f"自己網站上今天有狗，最新一隻刊登於 {own[d['source']]}")
        elif not d.get("active") and d.get("source") in SINGLE_ORG and sum(counts.get(d["source"], {}).values()):
            # its own website lists dogs today (the list shows no dates): the group is running (decided 2026-12-05)
            n = sum(counts[d["source"]].values())
            d.update(active=True, active_why=f"自己網站上今天有 {n} 隻狗")
    apply_fixes(db)
    merge_duplicates(db)
    today = TODAY.isoformat()
    for d in db.values():
        # a donation box shows only an organisation that is active today AND whose donation page opened today
        ok = bool(d.get("active")) and bool(d.get("donate_ok")) and d.get("donate_checked") == today
        if ok:
            why = "今天確認組織活躍，捐款頁也打得開"
        elif not d.get("site"):
            why = "沒有自己的網站與捐款頁（公立收容所）"
        elif not d.get("active"):
            why = "今天沒有確認組織活躍"
        else:
            why = d.get("donate_why") or "今天沒有確認捐款頁"
        d.update(donation_box=ok, donation_box_why=why)
        # what this organisation is on the roster today: dogs for adoption, dogs that need help, a donation box
        c = counts.get(d.get("source"), {}) if d.get("source") in SINGLE_ORG else {}
        adopt = c.get("adopt", 0) or (not d.get("site") and bool(d.get("listed_today")))
        d["roles"] = [r for r, on in (("adopt", adopt), ("help", c.get("help", 0)), ("donate", ok)) if on]
    # active organisations first; the rest stay listed, after them
    rows = sorted(db.values(), key=lambda d: (not d.get("active"), d["kind"], d.get("cc") or "ZZ", d["name"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    active = sum(1 for d in rows if d.get("active"))
    print(f"directory: {len(rows)} organisations, {active} active, {done} checked today, "
          f"{len(todo) - done} waiting ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
