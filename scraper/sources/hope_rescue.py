"""UK: Hope Rescue (South Wales), dogs for adoption.

One list page; each card links to the dog's own page (/adopt-<name>).
"""
import re

from scraper.sources import cardlist

NAME = 'Hope Rescue（英國 南威爾斯）'
URL = 'https://www.hoperescue.org.uk/dogs-for-adoption'
COMPLETE = True
EXTRA = {}
HREF = r"hoperescue\.org\.uk/adopt-[^/]+$"
NAME_FIX = lambda n: (re.sub(r'^adopt\s+', '', n, flags=re.I).strip(), '')


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org='Hope Rescue', place='Llanharan, Wales', idp="gb-hoperescue", name_fix=NAME_FIX)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
