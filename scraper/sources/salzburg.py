"""Austria: Tierschutzverein für Stadt und Land Salzburg (Tierheim Salzburg), dogs looking for a home.

The shelter's own dog search page; each card links to the dog's own page.
"""
from scraper.sources import cardlist

NAME = 'Tierheim Salzburg（奧地利 薩爾斯堡）'
URL = 'https://tierheim-salzburg.at/searches?search=dog'
COMPLETE = True
EXTRA = {}
HREF = r"tierheim-salzburg\.at/searches/[^/?]+$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="AT", org='Tierschutzverein für Stadt und Land Salzburg', place='Salzburg', idp="at-salzburg")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
