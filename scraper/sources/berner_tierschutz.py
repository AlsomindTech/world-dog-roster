"""Switzerland: Berner Tierschutz (Bern), dogs at the shelter's reception list.

One list page; each card links to the dog's own page; the title is 'Name: Breed (note)'.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = 'Berner Tierschutz（瑞士 伯恩）'
URL = pick('https://www.bernertierschutz.ch/tierzentrum/tiervermittlung/tieradoption/liste-hunde-empfang/',
           'https://www.bernertierschutz.ch/tierzentrum/tiervermittlung/tieradoption/liste-katzen/')
COMPLETE = True
EXTRA = {}
# the cat page also shows other animals in a side list, so a cat's own address must name a cat
HREF = pick(r"bernertierschutz\.ch/tiere/[^/]+/?$",
            r"bernertierschutz\.ch/tiere/[^/]*(?:katze|kater|coon|perser|siam|bkh|ekh)[^/]*/?$")
NAME_FIX = lambda n: (n.split(':')[0].strip(), '')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CH", org='Berner Tierschutz', place='Bern', idp="ch-berner", name_fix=NAME_FIX)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
