"""Netherlands: Dierenasiel Utrecht, dogs; a dog whose status says placed (Geplaatst) is left out.

One list page; the picture of each dog is set as the background of its card.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "Dierenasiel Utrecht（荷蘭 烏特勒支）"
URL = pick("https://www.dierenasielutrecht.nl/honden/",
           "https://www.dierenasielutrecht.nl/katten/")
COMPLETE = True
EXTRA = {}
HREF = pick(r"dierenasielutrecht\.nl/honden/\d+/?$",
            r"dierenasielutrecht\.nl/katten/\d+/?$")


def has_name(card):
    """An animal's card says "Naam: ..."; a notice for visitors ("Nieuwe bezoekers") is linked in the same way."""
    return "naam" in (card.get("text") or "").lower()


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="NL", org="Dierenasiel Utrecht", place="Utrecht", idp="nl-utrecht",
                                      keep=has_name)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
