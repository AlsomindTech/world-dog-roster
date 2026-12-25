"""Germany: Tierheim München (Tierschutzverein München e.V.), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo, name and number, sex and breed.
"""
import re

from scraper import kinds
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "Tierheim München（德國 慕尼黑）"
URL = pick("https://tierschutzverein-muenchen.de/tiervermittlung/tierheim/hunde",
           "https://tierschutzverein-muenchen.de/tiervermittlung/tierheim/katzen",
           lists("https://tierschutzverein-muenchen.de/tiervermittlung/tierheim/kleintiere",
                 "https://tierschutzverein-muenchen.de/tiervermittlung/tierheim/bauernhof-tiere"))
COMPLETE = True
EXTRA = {}
HREF = pick(r"/tiervermittlung/tierheim/hunde/\d+/?$",
            r"/tiervermittlung/tierheim/katzen/\d+/?$",
            r"/tiervermittlung/tierheim/(?:kleintiere|bauernhof-tiere)/\d+/?$")


def split_number(name):
    m = re.match(r"^(.*?)\s+(\d{5,})$", name)
    return (m.group(1), m.group(2)) if m else (name, "")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org="Tierheim München", place="München",
                                      idp="de-thmuc", name_fix=split_number)
    if OTHER:  # "Kleintiere, Zwergkaninchen Farbe: ...": the words after the group are the kind or breed
        for r in recs:
            m = re.search(r"(?:Kleintiere|Bauernhoftiere),\s*(.+?)\s+(?:Farben?|Geschlecht|Kastriert):", r["note"] + " Farbe:")
            if m:
                r["breed"] = m.group(1)[:60]
            if r["breed"]:
                r["kind"] = kinds.kind_of([r["breed"]], "", r["breed"]) or r["kind"]
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
