"""Netherlands: Dierenasiel Utrecht, dogs; a dog whose status says placed (Geplaatst) is left out.

One list page; the picture of each dog is set as the background of its card.
"""
from scraper.sources import cardlist

NAME = "Dierenasiel Utrecht（荷蘭 烏特勒支）"
URL = "https://www.dierenasielutrecht.nl/honden/"
COMPLETE = True
EXTRA = {}
HREF = r"dierenasielutrecht\.nl/honden/\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="NL", org="Dierenasiel Utrecht", place="Utrecht", idp="nl-utrecht")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
