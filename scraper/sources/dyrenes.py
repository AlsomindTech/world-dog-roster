"""Denmark: Dyrenes Beskyttelse, animals for adoption at its shelters (internater); dogs only (filter 1140 = Hund).

Pages are counted from 0 (&page=1 is the second page).
"""
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "Dyrenes Beskyttelse（丹麥）"
KIND = pick("1140", "1139", "1141")  # Hund, Kat, Kanin
URL = f"https://www.dyrenesbeskyttelse.dk/adopter-et-dyr?species%5B{KIND}%5D={KIND}"
if OTHER:  # Kanin (rabbits), Gnaver (rodents), Fugl (birds), Øvrige (all others)
    LIST = "https://www.dyrenesbeskyttelse.dk/adopter-et-dyr?species%5B{0}%5D={0}"
    URL = lists(*((LIST.format(k), about, LIST.format(k) + "&page={m}") for k, about in (
        ("1141", "rabbit"), ("1144", "small"), ("1143", "bird"), ("1142", ""))))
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
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
