"""Austria: Tierschutz Austria (Wiener Tierschutzverein, Vösendorf), dogs for adoption.

The dog list (animalGroup=Hund) shows every dog with its own page, photo, sex, age, breed and number.
"""
import re

from scraper import kinds
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "Tierschutz Austria（奧地利 維也納）"
URL = pick("https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Hund&animalFrom=0&animalTo=25",
           "https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Katze&animalFrom=0&animalTo=25",
           "https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=SonstigeTiere&animalFrom=0&animalTo=25")
COMPLETE = True
EXTRA = {}
HREF = r"tierschutz-austria\.at/tiervermittlung/unsere-tiere/[^/?#]+/?$"
PAGE = pick("https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Hund&animalFrom={o}&animalTo={e}",
            "https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Katze&animalFrom={o}&animalTo={e}",
            "https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=SonstigeTiere&animalFrom={o}&animalTo={e}")
# wild animals on the shelter's list of other animals (monkeys, lemurs, raccoons, coypus): people may not keep them at home
WILD = re.compile(r"Rasse:\s*(?:Affe|Wildtier|Waschbär|Nutria|Katta)", re.I)
KEEP = pick(None, None, lambda c: not WILD.search(c.get("text") or ""))


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, step=25, max_pages=30, cc="AT",
                                      org="Tierschutz Austria", place="Wien", idp="at-tsa", keep=KEEP)
    if OTHER:  # groups are listed under the name of the species ("Legewachteln"), more exact than the breed ("Huhn")
        for r in recs:
            r["kind"] = kinds.find(r["name"]) or r["kind"]
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
