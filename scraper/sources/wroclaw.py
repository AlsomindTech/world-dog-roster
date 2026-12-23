"""Poland: Wrocław animal shelter (TOZ Schronisko dla Bezdomnych Zwierząt we Wrocławiu), dogs for adoption.

Twelve dogs a page; each card shows the registry number and the day the dog came in.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "Schronisko dla Bezdomnych Zwierząt we Wrocławiu（波蘭 弗羅茨瓦夫）"
URL = pick("https://schroniskowroclaw.pl/gatunek-zwierzecia/psy/",
           "https://schroniskowroclaw.pl/gatunek-zwierzecia/koty/")
COMPLETE = True
EXTRA = {}
HREF = r"schroniskowroclaw\.pl/zwierzeta/[^/]+/?$"
PAGE = pick("https://schroniskowroclaw.pl/gatunek-zwierzecia/psy/page/{n}/",
            "https://schroniskowroclaw.pl/gatunek-zwierzecia/koty/page/{n}/")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=40, cc="PL", org="Schronisko we Wrocławiu",
                                      place="Wrocław", idp="pl-wroclaw")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
