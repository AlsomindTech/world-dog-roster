"""US: Exotic Bird Rescue of Oregon, parrots and other pet birds waiting for a home.

One list page; each card links to the bird's own page and shows photo, name and species. Birds marked "Recently Adopted"
are left out.
"""
import re

from scraper import kinds
from scraper.sources import cardlist

NAME = "Exotic Bird Rescue of Oregon（美國 奧勒岡州，鳥類救援）"
URL = "https://www.ebroregon.org/our-birds"
COMPLETE = True
EXTRA = {}
HREF = r"ebroregon\.org/available-birds/[^/?]+$"
TEXTS = {}


def remember(card):
    TEXTS[card["link"]] = card.get("text") or ""
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="US", org="Exotic Bird Rescue of Oregon", place="Oregon", idp="us-ebr",
                                      keep=remember, given="bird")
    for r in recs:
        # the card's text starts with the names of its picture files and "1/4"; then label, name and species
        text = re.split(r"(?<!\d)\d{1,2}/\d{1,2}\s", TEXTS.get(r["link"], ""))[-1].replace("\u200b", " ")
        text = " ".join(text.split())
        species = text.split(r["name"], 1)[1].strip() if r["name"] in text else text
        r["breed"], r["note"] = species[:60], text[:100]
        r["kind"] = kinds.kind_of([species], "bird", species)
        r["photo"] = re.sub(r"(/media/[^/]+)/v1/.*$", r"\1/v1/fit/w_640,h_640,q_80/bird.jpg", r["photo"])  # not the tiny preview
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no birds parsed")
    return recs
