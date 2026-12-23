"""Denmark: Dyrenes Beskyttelse, animals for adoption at its shelters (internater); dogs only (filter 1140 = Hund).

Pages are counted from 0 (&page=1 is the second page).
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "Dyrenes Beskyttelse（丹麥）"
KIND = pick("1140", "1139")  # Hund, Kat
URL = f"https://www.dyrenesbeskyttelse.dk/adopter-et-dyr?species%5B{KIND}%5D={KIND}"
COMPLETE = True
EXTRA = {}
HREF = r"dyrenesbeskyttelse\.dk/adopter/[^/]+/d-\d+/?$"
PAGE = URL + "&page={m}"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=20, cc="DK", org="Dyrenes Beskyttelse",
                                      place="Danmark", idp="dk-dyrenes")
    for r in recs:  # the shelter is in the address: /adopter/fyns-internat/d-23217
        part = r["link"].split("/adopter/")[1].split("/")[0]
        r["place"] = part.replace("-", " ").title()
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
