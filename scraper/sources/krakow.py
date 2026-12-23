"""Poland: Kraków animal shelter (Schronisko dla Bezdomnych Zwierząt w Krakowie, KTOZ), dogs for adoption.

The list filtered to dogs (f_type=pies), twelve a page; each card shows the date the dog was put on the list.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "Schronisko dla Bezdomnych Zwierząt w Krakowie（波蘭 克拉科夫）"
URL = pick("https://www.schronisko.krakow.pl/adoptuj/?f_type=pies",
           "https://www.schronisko.krakow.pl/adoptuj/?f_type=kot")
COMPLETE = True
EXTRA = {}
HREF = r"schronisko\.krakow\.pl/zwierzeta/[^/]+/?$"
PAGE = pick("https://www.schronisko.krakow.pl/adoptuj/page/{n}/?f_type=pies",
            "https://www.schronisko.krakow.pl/adoptuj/page/{n}/?f_type=kot")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=40, cc="PL", org="Schronisko w Krakowie",
                                      place="Kraków", idp="pl-krakow", date_is_since=True)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
