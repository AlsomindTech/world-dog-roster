"""UK: Many Tears Animal Rescue (Llanelli, Wales), dogs for adoption.

The list is split into pages (?page=2 ...); each card links to the dog's own page; the photo is the card's background.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Many Tears Animal Rescue（英國 威爾斯）'
URL = pick('https://www.manytearsrescue.org/adopt/dogs/',
           'https://www.manytearsrescue.org/adopt/cats/')
COMPLETE = True
EXTRA = {}
HREF = pick(r"manytearsrescue\.org/adopt/dogs/\d+/?$",
            r"manytearsrescue\.org/adopt/cats/\d+/?$")
PAGE_URL = pick('https://www.manytearsrescue.org/adopt/dogs/?page={n}',
                'https://www.manytearsrescue.org/adopt/cats/?page={n}')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="GB", org='Many Tears Animal Rescue', place='Llanelli, Wales', idp="gb-manytears", max_pages=40)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
