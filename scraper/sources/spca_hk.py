"""Hong Kong: Hong Kong SPCA 香港愛護動物協會, animals for adoption in its homing centres.

The list can be asked for one kind of animal, 12 animals a page; a card shows photo, name, breed, sex and birthday. The
animal's own page adds the centre, its character and a text, and a note when an application for the animal is being looked at
("temporary hold"); such an animal is left out.
"""
import re

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.sources import cardlist
from scraper.species import OTHER, pick
from scraper.words import TODAY, not_offered, story_note

NAME = "Hong Kong SPCA 香港愛護動物協會"
URL = "https://www.spca.org.hk/adoption/animals-for-adoption/"
COMPLETE = True
EXTRA = {}
# number of the kind in the list's filter, what it is about (see kinds.py)
WANTED = pick(((5, ""),), ((3, ""),), ((7, "rabbit"), (9, "small"), (2, "bird"), (4, "turtle"), (8, "reptile"), (6, "")))
PAGE = URL + "{at}?sel_center=&sel_specie={kind}&num_no=&paged={n}"
SEX = {"Male": "公", "Female": "母"}


def list_cards(html_text, base, given=""):
    """The animals of one list page."""
    out = []
    for a in BeautifulSoup(html_text, "lxml").select('a[href*="animals-for-adoption-details?code="]'):
        num = re.search(r"code=(\d+)", a["href"]).group(1)
        lines = [clean(x.get_text(" ")) for x in a.parent.find_all("div", recursive=False)]
        name = clean(a.get_text(" "))
        if not name or len(lines) < 2:
            continue
        breed, about = lines[0], lines[1]
        born = re.search(r"\d{4}-\d\d-\d\d", about)
        rec = {"id": f"hk-spca-{num}", "cc": "HK", "name": name[:60], "breed": breed, "sex": SEX.get(re.match(r"\w*", about).group(0), "未標示"),
               "age": f"born {born.group(0)}" if born else "", "place": "Hong Kong", "org": "Hong Kong SPCA 香港愛護動物協會", "status": "listed",
               "photo": cardlist.photo_of({"node": a}, base), "link": a["href"], "ref": num, "note": ""}
        if SEX.get(re.match(r"\w*", about).group(0)):
            rec["neutered"] = "desexed" in about.lower()
        if OTHER:
            rec["kind"] = kinds.kind_of([breed, name], given, breed)
        out.append(rec)
    return out


def add_page(rec, html_text):
    """Fill in the record from the animal's own page. Returns True when the page says that it is not offered now."""
    soup = BeautifulSoup(html_text, "lxml")
    notes = ""
    for label in soup.select(".info-box .info-label"):
        what = clean(label.get_text(" "))
        value = clean(label.parent.get_text(" "))
        if what.startswith("CENTRE"):
            rec["place"] = "Hong Kong, " + value.replace(what, "").strip()
        elif what.startswith("NOTE"):
            notes = value
    about = next((h for h in soup.find_all("h2") if clean(h.get_text(" ")).upper() == "ABOUT ME"), None)
    if about is not None:
        words = []
        for x in about.next_siblings:
            if getattr(x, "name", None) == "hr":
                break
            words.append(x.get_text(" ") if hasattr(x, "get_text") else str(x))
        story = clean(" ".join(words))
        rec["note"] = story_note(story)
        if TODAY.search(story):
            return True
    return bool(re.search(r"\bhold\b(?!\s*w)", notes, re.I))  # "temporary hold"; "hold w PN 123" only names a companion


def fetch(f):
    found = {}
    for kind, given in WANTED:
        for n in range(1, 41):
            r = f.get(PAGE.format(kind=kind, n=n, at=f"page/{n}/" if n > 1 else ""), timeout=60)
            r.raise_for_status()
            part = list_cards(r.text, r.url, given)
            found.update({x["id"]: x for x in part if x["id"] not in found})
            if len(part) < 12:
                break
    recs, held, failed = [], 0, 0
    for rec in found.values():
        try:
            r = f.get(rec["link"], timeout=40, retries=1)
            r.raise_for_status()
        except Exception:
            failed += 1  # not known whether it is on hold: left out today
            continue
        if add_page(rec, r.text) or not_offered(rec["name"]):
            held += 1
            continue
        recs.append(rec)
    EXTRA.update({"listed": len(found), "on_hold": held, "page_not_read": failed})
    if failed > len(found) * 0.3:
        raise RuntimeError(f"{failed} of {len(found)} pages were not read")
    if not found and not OTHER:
        raise RuntimeError("no animals parsed")
    return recs
