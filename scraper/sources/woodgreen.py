"""UK: Woodgreen Pets Charity (Cambridgeshire), dogs for adoption.

The dogs page; each card links to the dog's own page (the address ends with -dog).
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Woodgreen Pets Charity（英國 劍橋郡）'
URL = pick('https://woodgreen.org.uk/adoption-and-rehoming/adopt-a-rescue-dog/',
           'https://woodgreen.org.uk/adoption-and-rehoming/adopt-a-rescue-cat/')
COMPLETE = True
EXTRA = {}
HREF = pick(r"woodgreen\.org\.uk/pets/[^/]+-dog/?$",
            r"woodgreen\.org\.uk/pets/[^/]+-cat/?$")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org='Woodgreen Pets Charity', place='Godmanchester, Cambridgeshire', idp="gb-woodgreen")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
