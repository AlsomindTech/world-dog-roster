"""UK: Birmingham Dogs Home, dogs for adoption.

One list page; each card links to the dog's own page and shows photo, name, breed, age and sex.
"""
from scraper.sources import cardlist

NAME = 'Birmingham Dogs Home（英國 伯明罕）'
URL = 'https://birminghamdogshome.org.uk/our-dogs/meet-our-dogs/'
COMPLETE = True
EXTRA = {}
HREF = r"birminghamdogshome\.org\.uk/dogs/[^/]+-\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org='Birmingham Dogs Home', place='Birmingham', idp="gb-bdh")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
