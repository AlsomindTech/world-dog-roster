"""NOT USED (checked 2026-12-10): the "dogs for adoption" list also holds dogs that the page itself marks as
collected by their owners ("odebrany"), even a dog that came in the day before, so it is not a list of dogs
that are offered. Kept only as a record of the check; run.py does not read it.

Poland: Schronisko dla Bezdomnych Zwierząt w Szczecinie (city shelter), dogs for adoption.

The list is split into pages (/psy-do-adopcji/2/ ...); each card links to the dog's own page and shows its photo and name.
"""
from scraper.sources import cardlist

NAME = 'Schronisko dla Bezdomnych Zwierząt w Szczecinie（波蘭 什切青）'
URL = 'https://schronisko.szczecin.pl/zwierzeta/psy-do-adopcji/'
COMPLETE = True
EXTRA = {}
HREF = r"schronisko\.szczecin\.pl/zwierze/[^/]+/?$"
PAGE_URL = 'https://schronisko.szczecin.pl/zwierzeta/psy-do-adopcji/{n}/'


def fetch(f):
    raise RuntimeError("not used: the list also holds dogs already collected by their owners")
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="PL", org='Schronisko dla Bezdomnych Zwierząt w Szczecinie', place='Szczecin', idp="pl-szczecin", max_pages=40)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
