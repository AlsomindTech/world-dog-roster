"""Austria: Tierschutzverein für Tirol 1881 (Innsbruck), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo and name.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Tierschutzverein für Tirol 1881（奧地利 提洛邦 因斯布魯克）'
URL = pick('https://www.tierschutzverein-tirol.at/hund-adoptieren/',
           'https://www.tierschutzverein-tirol.at/katze-adoptieren/')
COMPLETE = True
EXTRA = {}
HREF = r"tierschutzverein-tirol\.at/project/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="AT", org='Tierschutzverein für Tirol 1881', place='Innsbruck', idp="at-tirol")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
