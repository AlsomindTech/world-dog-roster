"""France: SPA de Lyon et du Sud-Est, animals for adoption at its Brignais and Dompierre shelters; dogs only.

The list opens each animal in a window, so the card has no link of its own, but it carries the number of the animal's page
(data-pid): the site's address /?p=<number> leads to that page. (Its long address cannot be guessed: some are
/animaux/re344998-zyon/, others only /animaux/re344483/.)
"""
import re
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
        page = item.select_one("[data-pid]")
        if not re.fullmatch(r"[A-Z]{1,3}\d{4,}", ref) or not name or page is None or not page["data-pid"].isdigit():
            continue
        img = item.find("img")
        photo = img_url(img, base) if img is not None else ""
        if "placeholder" in photo:
            photo = ""  # no photo yet: the dog stays in the data files, not on the page
        rec = {"id": "fr-spalyon-" + ref.lower(), "cc": "FR", "name": name.title()[:60], "breed": "", "sex": "未標示",
               "age": "", "place": place, "org": "SPA de Lyon et du Sud-Est", "status": "listed", "photo": photo,
               "link": urljoin(base, f"/?p={page['data-pid']}"), "ref": ref, "note": "", "since": ""}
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
