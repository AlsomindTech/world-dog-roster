"""Austria: Tierschutzverein für Stadt und Land Salzburg (Tierheim Salzburg), dogs looking for a home.

The shelter's own dog search page; each card links to the dog's own page.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = 'Tierheim Salzburg（奧地利 薩爾斯堡）'
URL = pick('https://tierheim-salzburg.at/searches?search=dog',
           'https://tierheim-salzburg.at/searches?search=cat',
           'https://tierheim-salzburg.at/searches')
COMPLETE = True
EXTRA = {}
HREF = r"tierheim-salzburg\.at/searches/[^/?]+$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="AT", org='Tierschutzverein für Stadt und Land Salzburg', place='Salzburg', idp="at-salzburg")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
