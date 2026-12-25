"""Switzerland: Berner Tierschutz (Bern), dogs at the shelter's reception list.

One list page; each card links to the dog's own page; the title is 'Name: Breed (note)'.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = 'Berner Tierschutz（瑞士 伯恩）'
URL = pick('https://www.bernertierschutz.ch/tierzentrum/tiervermittlung/tieradoption/liste-hunde-empfang/',
           'https://www.bernertierschutz.ch/tierzentrum/tiervermittlung/tieradoption/liste-katzen/',
           'https://www.bernertierschutz.ch/tierzentrum/tiervermittlung/tieradoption/liste-kleintiere/')
COMPLETE = True
EXTRA = {}
# the cat page also shows other animals in a side list, so a cat's own address must name a cat
HREF = pick(r"bernertierschutz\.ch/tiere/[^/]+/?$",
            r"bernertierschutz\.ch/tiere/[^/]*(?:katze|kater|coon|perser|siam|bkh|ekh)[^/]*/?$",
            r"bernertierschutz\.ch/tiere/[^/]+/?$")
KEEP = pick(None, None, lambda c: "Kleintiere" in (c.get("text") or ""))  # the side list names dogs and cats too
NAME_FIX = lambda n: (n.split(':')[0].strip(), '')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CH", org='Berner Tierschutz', place='Bern', idp="ch-berner", name_fix=NAME_FIX, keep=KEEP,
                                      name_from=r"^(?:\w+ Tieradoption )?([^:]{2,40}): ")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
