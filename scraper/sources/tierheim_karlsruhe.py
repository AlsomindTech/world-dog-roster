"""Germany: Tierheim Karlsruhe (Tierschutzverein Karlsruhe), dogs for adoption, at the shelter or in foster homes.

One list page; each card links to the dog's own page and shows photo, sex, birth date and breed.
The card's heading is "Steckbrief" (profile), so the name is the first word of the card instead.
"""
import re

from scraper.sources import cardlist
from scraper.species import CAT, OTHER, pick

NAME = "Tierheim Karlsruhe（德國 卡爾斯魯爾）"
URL = pick("https://www.tierheim-karlsruhe.de/hunde/",
           "https://www.tierheim-karlsruhe.de/katzen/",
           "https://www.tierheim-karlsruhe.de/kleintiere/")
COMPLETE = True
EXTRA = {}
HREF = pick(r"tierheim-karlsruhe\.de/tiere/hunde(-in-pflegestellen)?/[^/]+/?$",
            r"tierheim-karlsruhe\.de/tiere/katzen/[^/]+/?$",
            r"tierheim-karlsruhe\.de/tiere/kleintiere/[^/]+/?$")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org="Tierschutzverein Karlsruhe", place="Karlsruhe",
                                      idp="de-karlsruhe", date_is_born=True, name_from=r"^(.{1,60}?)\s*(?:\([^)]*\)\s*)?Steckbrief\b")
    for r in recs:
        if OTHER:  # "Tierart Kaninchen"; "Kornnatter – Kaba"
            m = re.search(r"Tierart\s+(.+?)\s+(?:Geschlecht|Anzahl|Geboren|Abgabegrund)", r.get("note") or "")
            if m:
                r["breed"] = m.group(1)[:60]
            r["name"] = re.sub(r"^[^–]{3,40}\s+–\s+", "", r["name"])
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
