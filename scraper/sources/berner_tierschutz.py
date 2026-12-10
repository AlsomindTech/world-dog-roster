"""Switzerland: Berner Tierschutz (Bern), dogs at the shelter's reception list.

One list page; each card links to the dog's own page; the title is 'Name: Breed (note)'.
"""
import re

from scraper.sources import cardlist

NAME = 'Berner Tierschutz（瑞士 伯恩）'
URL = 'https://www.bernertierschutz.ch/tierzentrum/tiervermittlung/tieradoption/liste-hunde-empfang/'
COMPLETE = True
EXTRA = {}
HREF = r"bernertierschutz\.ch/tiere/[^/]+/?$"
NAME_FIX = lambda n: (n.split(':')[0].strip(), '')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CH", org='Berner Tierschutz', place='Bern', idp="ch-berner", name_fix=NAME_FIX)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
