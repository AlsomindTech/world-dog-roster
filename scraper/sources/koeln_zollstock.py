"""Germany: Tierheim Köln-Zollstock (Cologne), dogs for adoption.

One list page; each card links to the dog's page (?id=...) and shows photo, name, breed and birth date.
Cards that say the dog is on trial in a new home ("zur Probe") are left out like reserved dogs.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Tierheim Köln-Zollstock（德國 科隆）'
URL = pick('https://www.tierheim-koeln-zollstock.de/tiervermittlung/hunde/',
           'https://www.tierheim-koeln-zollstock.de/tiervermittlung/katzen/')
COMPLETE = True
EXTRA = {}
HREF = pick(r"tierheim-koeln-zollstock\.de/tiervermittlung/hunde/\?id=\d+$",
            r"tierheim-koeln-zollstock\.de/tiervermittlung/katzen/\?id=\d+$")
NAME_FIX = lambda n: (re.split(r'\s*//\s*', n)[0].strip(), '')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org='Tierheim Köln-Zollstock', place='Köln', idp="de-koelnzollstock", key_from_query=True, date_is_born=True, name_fix=NAME_FIX)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
