"""France: SPA de Lyon et du Sud-Est, animals for adoption at its Brignais and Dompierre shelters; dogs only.

The list opens each animal in a window, so the card has no link of its own; the animal's own page is
/animaux/<file number>-<name>/ on the same site (the file number, e.g. RE345475, is on the card).
"""
import re
import unicodedata
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean, img_url
from scraper.species import OTHER, pick

NAME = "SPA de Lyon et du Sud-Est（法國 里昂）"
URL = "https://www.spa-lyon.org/les-animaux/les-animaux-a-brignais/"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both
LISTS = (("Brignais", URL), ("Dompierre-sur-Veyle", "https://www.spa-lyon.org/les-animaux/adopter-a-dompierre/"))
SIZE = {"PETIT": "S", "MOYEN": "M", "GRAND": "L"}


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def parse(html_text, base, place):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for item in soup.select("div.grid-item"):
        classes = item.get("class") or []
        if ("chien" in classes or "chat" in classes) if OTHER else pick("chien", "chat") not in classes:
            continue  # only this run's animals
        leg = item.select_one("p.legende")
        if leg is None:
            continue
        span = leg.find("span")
        ref = clean(span.get_text()).strip("()") if span else ""
        if span:
            span.extract()
        name = clean(leg.get_text(" "))
        if not re.fullmatch(r"[A-Z]{1,3}\d{4,}", ref) or not name:
            continue
        img = item.find("img")
        photo = img_url(img, base) if img is not None else ""
        if "placeholder" in photo:
            photo = ""  # no photo yet: the dog stays in the data files, not on the page
        rec = {"id": "fr-spalyon-" + ref.lower(), "cc": "FR", "name": name.title()[:60], "breed": "", "sex": "未標示",
               "age": "", "place": place, "org": "SPA de Lyon et du Sud-Est", "status": "listed", "photo": photo,
               "link": urljoin(base, f"/animaux/{ref.lower()}-{slug(name)}/"), "ref": ref, "note": "", "since": ""}
        size = next((SIZE[c] for c in classes if c in SIZE), "")
        if size:
            rec["size"] = size
        out.append(rec)
    return out


def fetch(f):
    recs = []
    for place, url in LISTS:
        r = f.get(url, timeout=60)
        r.raise_for_status()
        part = parse(r.text, r.url, place)
        EXTRA[place] = len(part)
        recs += part
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
