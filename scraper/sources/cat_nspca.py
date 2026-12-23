"""Ireland: NSPCA (National Society for the Prevention of Cruelty to Animals, Dublin), cats for adoption.

Cats only: read in the cat run (see species.py).
"""
from scraper.sources import cardlist

NAME = "NSPCA（愛爾蘭 都柏林）"
URL = "https://nspca.ie/adopt-a-pet/adopt-a-cat/"
COMPLETE = True
EXTRA = {}
HREF = r"nspca\.ie/pet/(?!outdoor-stable-cats)[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="IE", org="NSPCA", place="Dublin", idp="ie-nspca")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
