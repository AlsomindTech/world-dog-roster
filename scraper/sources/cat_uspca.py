"""UK: Ulster Society for the Prevention of Cruelty to Animals (Northern Ireland), cats for adoption.

Cats only: read in the cat run (see species.py).
"""
from scraper.sources import cardlist

NAME = "Ulster SPCA（英國 北愛爾蘭）"
URL = "https://uspca.co.uk/adopt-a-pet/meet-our-cats"
COMPLETE = True
EXTRA = {}
HREF = r"uspca\.co\.uk/animals/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org="Ulster SPCA", place="Northern Ireland", idp="gb-uspca")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
