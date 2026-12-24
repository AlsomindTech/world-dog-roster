"""Poland: Fundacja Azyl Dla Królików (Toruń), a rabbit shelter; rabbits waiting for adoption.

One list page; each card links to the rabbit's own page and shows photo, name, age and sex.
"""
from scraper.sources import cardlist

NAME = "Fundacja Azyl Dla Królików（波蘭 托倫，兔子收容所）"
URL = "https://azyl.torun.pl/kroliki-oczekujace-na-adopcje/"
COMPLETE = True
OWN_PAGES = True  # "Status: Adopcja w toku" (adoption in progress) stands only on the rabbit's own page
EXTRA = {}
HREF = r"azyl\.torun\.pl/kroliki-do-adopcji/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="PL", org="Fundacja Azyl Dla Królików", place="Toruń", idp="pl-azyltorun", given="rabbit")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no rabbits parsed")
    return recs
