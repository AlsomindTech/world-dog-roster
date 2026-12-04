"""Germany: Hamburger Tierschutzverein von 1841 e.V. (Tierheim Süderstraße), dogs for adoption.

The list shows ten dogs a page (?start=10, 20 ...); cards marked reserved are left out.
"""
from scraper.sources import cardlist

NAME = "Hamburger Tierschutzverein（德國 漢堡）"
URL = "https://www.hamburger-tierschutzverein.de/tiervermittlung/hunde"
COMPLETE = True
EXTRA = {}
HREF = r"/tiervermittlung/hunde/\d+[^/?]*/?$"
PAGE = "https://www.hamburger-tierschutzverein.de/tiervermittlung/hunde?start={o}"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, step=10, max_pages=40, cc="DE",
                                      org="Hamburger Tierschutzverein", place="Hamburg", idp="de-hhtsv")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
