"""Belgium (Flanders): adopteereendier.be, the Flemish government's register where every recognised Flemish
animal shelter puts the animals it has for adoption; dogs only.

The shelters enter their animals here themselves (it is their own listing system, not a copy of another site);
each dog has its own page here. Sixteen dogs a page (?page=2 ...).
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "adopteereendier.be（比利時 法蘭德斯 政府登錄的收容所）"
URL = pick("https://www.adopteereendier.be/honden",
           "https://www.adopteereendier.be/katten")
COMPLETE = True
EXTRA = {}
HREF = pick(r"adopteereendier\.be/honden/\d+/[^/?#]+$",
            r"adopteereendier\.be/katten/\d+/[^/?#]+$")
PAGE = pick("https://www.adopteereendier.be/honden?page={n}",
            "https://www.adopteereendier.be/katten?page={n}")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=80, cc="BE",
                                      org="Vlaamse erkende dierenasielen", place="Vlaanderen", idp="be-adopteer")
    for r in recs:  # the dog's number is in its address: /honden/144308/blanche
        r["id"] = "be-adopteer-" + r["link"].rstrip("/").split(pick("/honden/", "/katten/"))[1].split("/")[0]
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
