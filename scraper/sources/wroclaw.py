"""Poland: Wrocław animal shelter (TOZ Schronisko dla Bezdomnych Zwierząt we Wrocławiu), dogs for adoption.

Twelve dogs a page; each card shows the registry number and the day the dog came in.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "Schronisko dla Bezdomnych Zwierząt we Wrocławiu（波蘭 弗羅茨瓦夫）"
URL = pick("https://schroniskowroclaw.pl/gatunek-zwierzecia/psy/",
           "https://schroniskowroclaw.pl/gatunek-zwierzecia/koty/",
           "https://schroniskowroclaw.pl/gatunek-zwierzecia/inne/")
COMPLETE = True
EXTRA = {}
HREF = r"schroniskowroclaw\.pl/zwierzeta/[^/]+/?$"
PAGE = pick("https://schroniskowroclaw.pl/gatunek-zwierzecia/psy/page/{n}/",
            "https://schroniskowroclaw.pl/gatunek-zwierzecia/koty/page/{n}/",
            "https://schroniskowroclaw.pl/gatunek-zwierzecia/inne/page/{n}/")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=40, cc="PL", org="Schronisko we Wrocławiu",
                                      place="Wrocław", idp="pl-wroclaw")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
