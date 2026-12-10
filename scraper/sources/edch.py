"""UK: Edinburgh Dog and Cat Home, dogs for adoption.

The dogs-only list page; each card links to the dog's own page and shows photo, name and age.
"""
from scraper.sources import cardlist

NAME = 'Edinburgh Dog and Cat Home（英國 愛丁堡）'
URL = 'https://edch.org.uk/dogs/meet-our-dogs/'
COMPLETE = True
EXTRA = {}
HREF = r"edch\.org\.uk/pet/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org='Edinburgh Dog and Cat Home', place='Edinburgh', idp="gb-edch")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
