"""US: Austin Pets Alive! (Austin, Texas), dogs for adoption.

One list page; each card links to the dog's own page (apa-a-<number>) and shows photo, name, age and sex.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = 'Austin Pets Alive!（美國 德州 奧斯汀）'
URL = pick('https://www.austinpetsalive.org/adopt/dogs',
           'https://www.austinpetsalive.org/adopt/cats',
           'https://www.austinpetsalive.org/adopt/other-animals')
COMPLETE = False  # the page shows one set of dogs (no further pages); others are only seen on later days
OWN_PAGES = True  # the list still shows animals whose own page says "no longer available for adoption"
EXTRA = {}
HREF = pick(r"austinpetsalive\.org/adopt/dogs/apa-a-\d+/?$",
            r"austinpetsalive\.org/adopt/cats/apa-a-\d+/?$",
            r"austinpetsalive\.org/adopt/(?!dogs|cats)[a-z\-]+/apa-a-\d+/?$")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="US", org='Austin Pets Alive!', place='Austin, Texas', idp="us-apa")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
