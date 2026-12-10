"""UK: Many Tears Animal Rescue (Llanelli, Wales), dogs for adoption.

The list is split into pages (?page=2 ...); each card links to the dog's own page; the photo is the card's background.
"""
from scraper.sources import cardlist

NAME = 'Many Tears Animal Rescue（英國 威爾斯）'
URL = 'https://www.manytearsrescue.org/adopt/dogs/'
COMPLETE = True
EXTRA = {}
HREF = r"manytearsrescue\.org/adopt/dogs/\d+/?$"
PAGE_URL = 'https://www.manytearsrescue.org/adopt/dogs/?page={n}'


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="GB", org='Many Tears Animal Rescue', place='Llanelli, Wales', idp="gb-manytears", max_pages=40)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
