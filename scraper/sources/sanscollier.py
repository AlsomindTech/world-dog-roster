"""Belgium: Sans Collier (refuge in Perwez, Walloon Brabant), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo, breed, sex and birth date.
"""
from scraper.sources import cardlist

NAME = "Sans Collier（比利時 瓦隆）"
URL = "https://www.sanscollier.be/chiens-a-adopter/"
COMPLETE = True
EXTRA = {}
HREF = r"sanscollier\.be/chien/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="BE", org="Sans Collier", place="Perwez", idp="be-sanscollier")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
