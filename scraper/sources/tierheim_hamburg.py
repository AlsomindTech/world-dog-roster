"""Germany: Hamburger Tierschutzverein von 1841 e.V. (Tierheim Süderstraße), dogs for adoption.

The list shows ten dogs a page (?start=10, 20 ...); cards marked reserved are left out.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "Hamburger Tierschutzverein（德國 漢堡）"
HOME = "https://www.hamburger-tierschutzverein.de/tiervermittlung/"
URL = pick("https://www.hamburger-tierschutzverein.de/tiervermittlung/hunde",
           "https://www.hamburger-tierschutzverein.de/tiervermittlung/katzen",
           lists(*((HOME + x, about, HOME + x + "?start={o}") for x, about in (
               ("kleintiere", ""), ("voegel", "bird"), ("reptilien-amphibien-fische", ""), ("huf-und-klauentiere", "")))))
COMPLETE = True
EXTRA = {}
HREF = pick(r"/tiervermittlung/hunde/\d+[^/?]*/?$",
            r"/tiervermittlung/katzen/\d+[^/?]*/?$",
            r"/tiervermittlung/(?:kleintiere|voegel|reptilien-amphibien-fische|huf-und-klauentiere)/\d+[^/?]*/?$")
PAGE = pick("https://www.hamburger-tierschutzverein.de/tiervermittlung/hunde?start={o}",
            "https://www.hamburger-tierschutzverein.de/tiervermittlung/katzen?start={o}")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, step=10, max_pages=40, cc="DE",
                                      org="Hamburger Tierschutzverein", place="Hamburg", idp="de-hhtsv")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
