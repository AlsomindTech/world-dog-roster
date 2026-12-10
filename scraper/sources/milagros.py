"""Mexico: Milagros Caninos (dog sanctuary), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo and name.
"""
from scraper.sources import cardlist

NAME = 'Milagros Caninos（墨西哥）'
URL = 'https://www.milagroscaninos.org/adopciones/'
COMPLETE = True
EXTRA = {}
HREF = r"milagroscaninos\.org/adopcion/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="MX", org='Milagros Caninos', place='México', idp="mx-milagros")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
