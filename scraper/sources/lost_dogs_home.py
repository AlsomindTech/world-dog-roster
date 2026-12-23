"""Australia: The Lost Dogs' Home (Melbourne), dogs for adoption.

The list filtered to dogs is split into pages (&animals_page=2 ...); each card links to the dog's page (?ldh_id=...).
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = "The Lost Dogs' Home（澳洲 墨爾本）"
URL = pick('https://dogshome.com/adopt/?type=dog',
           'https://dogshome.com/adopt/?type=cat')
COMPLETE = True
EXTRA = {}
HREF = r"dogshome\.com/adopt/\?ldh_id=\d+$"
PAGE_URL = pick('https://dogshome.com/adopt/?type=dog&animals_page={n}',
                'https://dogshome.com/adopt/?type=cat&animals_page={n}')
NAME_FIX = lambda n: (re.sub(r'\s+(fe)?male$', '', n, flags=re.I).strip(), '')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="AU", org="The Lost Dogs' Home", place='Melbourne', idp="au-ldh", key_from_query=True, name_fix=NAME_FIX, max_pages=40)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
