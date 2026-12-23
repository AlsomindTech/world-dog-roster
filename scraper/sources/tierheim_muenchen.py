"""Germany: Tierheim München (Tierschutzverein München e.V.), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo, name and number, sex and breed.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = "Tierheim München（德國 慕尼黑）"
URL = pick("https://tierschutzverein-muenchen.de/tiervermittlung/tierheim/hunde",
           "https://tierschutzverein-muenchen.de/tiervermittlung/tierheim/katzen")
COMPLETE = True
EXTRA = {}
HREF = pick(r"/tiervermittlung/tierheim/hunde/\d+/?$",
            r"/tiervermittlung/tierheim/katzen/\d+/?$")


def split_number(name):
    m = re.match(r"^(.*?)\s+(\d{5,})$", name)
    return (m.group(1), m.group(2)) if m else (name, "")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org="Tierheim München", place="München",
                                      idp="de-thmuc", name_fix=split_number)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
