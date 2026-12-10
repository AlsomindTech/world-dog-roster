"""US: Austin Pets Alive! (Austin, Texas), dogs for adoption.

One list page; each card links to the dog's own page (apa-a-<number>) and shows photo, name, age and sex.
"""
from scraper.sources import cardlist

NAME = 'Austin Pets Alive!（美國 德州 奧斯汀）'
URL = 'https://www.austinpetsalive.org/adopt/dogs'
COMPLETE = False  # the page shows one set of dogs (no further pages); others are only seen on later days
EXTRA = {}
HREF = r"austinpetsalive\.org/adopt/dogs/apa-a-\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="US", org='Austin Pets Alive!', place='Austin, Texas', idp="us-apa")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
