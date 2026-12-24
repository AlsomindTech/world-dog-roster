"""Canada: Calgary Humane Society, dogs for adoption.

One list page of dogs; each card links to the dog's page (?id=...) and shows photo, name, breed, age and sex.
Some cards also carry a small badge picture (file name starting with ICON); the dog's photo is the PetPoint one.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "Calgary Humane Society（加拿大 卡加利）"
URL = pick("https://www.calgaryhumane.ca/adopt/dogs/",
           "https://www.calgaryhumane.ca/adopt/cats/",
           "https://www.calgaryhumane.ca/adopt/exotics/")
COMPLETE = True
OWN_PAGES = True  # "in the process of being adopted" stands only on the pet's own page
EXTRA = {}
HREF = pick(r"calgaryhumane\.ca/adopt/dogs/\?id=\d+$",
            r"calgaryhumane\.ca/adopt/cats/\?id=\d+$",
            r"calgaryhumane\.ca/adopt/(?:exotics|rabbits)/\?id=\d+$")


def real_photo(card):
    """Use the card's PetPoint photo when the first picture is a badge."""
    node = card.get("node")
    if "icon" in (card.get("img") or "").lower() and node is not None:
        for im in node.find_all("img"):
            src = im.get("src") or im.get("data-src") or ""
            if "petango.com" in src:
                card["img"] = src
                break
        else:
            card["img"] = ""
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CA", org="Calgary Humane Society", place="Calgary",
                                      idp="ca-calgary", key_from_query=True, keep=real_photo)
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
