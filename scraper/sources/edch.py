"""UK: Edinburgh Dog and Cat Home, dogs for adoption.

The dogs-only list page; each card links to the dog's own page and shows photo, name and age.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Edinburgh Dog and Cat Home（英國 愛丁堡）'
URL = pick('https://edch.org.uk/dogs/meet-our-dogs/',
           'https://edch.org.uk/cats/cats-for-adoption/')
COMPLETE = True
OWN_PAGES = True  # the card does not show "Adoption Status: Reserved! / Adopted!", the pet's own page does
EXTRA = {}
HREF = r"edch\.org\.uk/pet/[^/]+/?$"


def fetch(f):
    cardlist.TAKEN.clear()
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org='Edinburgh Dog and Cat Home', place='Edinburgh', idp="gb-edch")
    EXTRA["pages"] = pages
    if not recs and not cardlist.TAKEN:  # some days every cat on the page is marked "adopted"
        raise RuntimeError("no dogs parsed")
    return recs
