"""Canada: Toronto Humane Society, dogs for adoption.

One list page of dogs; each card links to the dog's page (?ID=...) and shows photo, name, sex, breed and age.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Toronto Humane Society（加拿大 多倫多）'
URL = pick('https://www.torontohumanesociety.com/dog-adopt-process/',
           'https://www.torontohumanesociety.com/adoption-and-rehoming/adopt/cats/')
COMPLETE = True
EXTRA = {}
HREF = r"torontohumanesociety\.com/pets-details/\?ID=\d+$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CA", org='Toronto Humane Society', place='Toronto', idp="ca-ths", key_from_query=True)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
