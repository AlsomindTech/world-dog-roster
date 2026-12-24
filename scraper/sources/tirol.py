"""Austria: Tierschutzverein für Tirol 1881 (Innsbruck), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo and name.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = 'Tierschutzverein für Tirol 1881（奧地利 提洛邦 因斯布魯克）'
URL = pick('https://www.tierschutzverein-tirol.at/hund-adoptieren/',
           'https://www.tierschutzverein-tirol.at/katze-adoptieren/',
           lists('https://www.tierschutzverein-tirol.at/andere-tiere-adoptieren/',
                 'https://www.tierschutzverein-tirol.at/reptilien-adoptieren/'))
COMPLETE = True
EXTRA = {}
HREF = r"tierschutzverein-tirol\.at/project/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="AT", org='Tierschutzverein für Tirol 1881', place='Innsbruck', idp="at-tirol")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
