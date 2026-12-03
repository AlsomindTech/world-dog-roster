"""Directory of organisations: whole-organisation contact and donation pages, built up a little every day.

Two kinds:
- rescue:  groups and shelters whose dogs are on the roster today, and the rescue groups in scraper/orgs.txt
- welfare: animal-protection organisations that are still active and were founded at least 5 years ago:
           those in Wikidata (instance of "animal welfare organization", Q1487973, or a subclass of it,
           with an official website, a founding date and no end date), plus scraper/directory_seed.txt

Every day up to CHECK_PER_DAY websites are opened (never checked first, then the oldest check). A site counts
as active when it opens and shows a date within the last year. The contact page, donation page, e-mail
addresses and phone numbers that the organisation publishes on its own site are saved. Nothing about people.

Runs after run.py on the GitHub runner. No AI service. Output: site/data/directory.json
"""
import datetime as dt
import email.utils
import glob
import json
import os
import re
import sys
import time
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402
from scraper.sources.orgs import WALL, newest_date  # noqa: E402

SITE = os.environ.get("SITE_DIR", "site")
OUT = os.path.join(SITE, "data", "directory.json")
HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_PER_DAY = int(os.environ.get("DIRECTORY_CHECKS", "80"))
RECHECK_DAYS = 30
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


SINGLE_ORG = ("spca_tw", "cawia", "doghome", "thara", "artt", "soidog", "battersea", "montgomery")
SITE_OF = {"montgomery": "https://www.montgomerycountymd.gov/animalservices/"}  # the source URL is a data portal


def slug(url):
    return re.sub(r"[^a-z0-9]+", "-", urlparse(url).netloc.lower().removeprefix("www.")).strip("-")


def load():
    try:
        return {d["id"]: d for d in json.load(open(OUT, encoding="utf-8"))}
    except (OSError, ValueError):
        return {}


def add(db, entry):
    """Add a new organisation or refresh the facts that came with it; checks already done are kept."""
    old = db.get(entry["id"])
    if old:
        for k in ("name", "cc", "founded", "wikidata", "kind", "phones_given", "note", "emails_given", "email_source"):
            if entry.get(k) and not old.get(k):
                old[k] = entry[k]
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
                     "cc": (s.get("countries") or [""])[0], "site": site, "listed_today": True})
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


def roster_orgs():
    """Names of the groups and shelters that have dogs on the roster today."""
    names = set()
    for path in glob.glob(os.path.join(SITE, "data", "c", "*.json")):
        try:
            names.update(r.get("org") or "" for r in json.load(open(path, encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return names


def from_contacts(db):
    """Rescue groups whose contact e-mail was looked up by hand (scraper/directory_contacts.txt)."""
    on_roster = roster_orgs()
    for line in open(os.path.join(HERE, "directory_contacts.txt"), encoding="utf-8"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, cc, name, url, mail, where = [x.strip() for x in line.split("|", 5)]
        key = slug(url) if url else re.sub(r"\W+", "", name.lower())
        add(db, {"id": f"{kind}-{key}", "kind": kind, "name": name, "cc": cc, "site": url,
                 "emails_given": [mail.lower()], "email_source": where})
        d = db[f"{kind}-{key}"]
        d["listed_today"] = d.get("listed_today") or name in on_roster
        if d["listed_today"]:
            d.update(active=True, active_why="名冊上今天有這個單位的狗")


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


def find_links(html_text, base):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_text, "lxml")
    contact = donate = ""
    emails, phones = [], []
    host = urlparse(base).netloc.removeprefix("www.")
    for a in soup.find_all("a", href=True):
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
        if not donate and DONATE.search(words) and not re.search(r"donald|london|dondurma", words, re.I):
            donate = url
    for m in EMAIL.finditer(soup.get_text(" ")):
        e = m.group(0).lower()
        if e not in emails and not e.endswith((".png", ".jpg", ".webp")) and len(emails) < 3:
            emails.append(e)
    return contact, donate, emails[:3], phones[:2], soup.get_text(" ")


def check(f, d):
    """Open the organisation's own site: still active? contact and donation pages?"""
    d["checked"] = TODAY.isoformat()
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
    if contact and (not emails or not phones):
        try:
            c = f.get(contact, timeout=45, retries=1)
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
        years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20\d\d)", text, re.I)]
        if years and max(years) >= TODAY.year - 1:
            newest = max(newest or "", f"{max(years)}-01-01")
            if newest < year_ago:
                newest = f"{TODAY.year - 1}-12-31" if max(years) == TODAY.year - 1 else newest
    given = d.get("emails_given") or []
    emails = (given + [x for x in emails if x not in given])[:3]  # the hand-checked address first
    d.update(contact_page=contact, donate_page=donate, emails=emails, phones=phones or d.get("phones_given", []),
             site=r.url, last_date_seen=newest)
    if d.get("listed_today"):
        d.update(active=True, active_why="名冊上今天有這個單位的狗")
    elif newest and newest >= year_ago:
        d.update(active=True, active_why=f"網站上看得到一年內的日期或版權年份（{newest[:4] if newest.endswith('-01-01') or newest.endswith('-12-31') else newest}）")
    else:
        d.update(active=False, active_why=f"一年內沒有看到更新（最新日期 {newest or '找不到'}）")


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
    due_before = (TODAY - dt.timedelta(days=RECHECK_DAYS)).isoformat()
    for d in db.values():
        if d.get("active") is False and "一年內沒有看到更新" in (d.get("active_why") or "") and not d.get("rule2"):
            d["checked"], d["rule2"] = "", True  # check again with the copyright-year rule
    todo = [d for d in db.values() if d.get("site") and (d.get("checked") or "") < due_before]
    todo.sort(key=lambda d: (d.get("checked") or "", d["kind"] != "rescue", d["id"]))
    done = 0
    for d in todo[:CHECK_PER_DAY]:
        check(f, d)
        done += 1
    for d in db.values():
        if d.get("listed_today"):  # dogs on the roster today: the group is running, even if its site did not open
            d.update(active=True, active_why="名冊上今天有這個單位的狗")
        if not d.get("emails") and d.get("emails_given"):
            d["emails"] = list(d["emails_given"])
    rows = sorted(db.values(), key=lambda d: (d["kind"], d.get("cc") or "ZZ", d["name"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    active = sum(1 for d in rows if d.get("active"))
    print(f"directory: {len(rows)} organisations, {active} active, {done} checked today, "
          f"{len(todo) - done} waiting ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
