"""Israel: SPCA Israel (Tel Aviv-Yafo), cats for adoption.

Cats only: read in the cat run (see species.py).
"""
import re

from scraper.sources import cardlist

NAME = "SPCA Israel צער בעלי חיים（以色列 特拉維夫）"
URL = "https://spca.co.il/%d7%90%d7%99%d7%9e%d7%95%d7%a6%d7%99%d7%9d/animal_type-cat/"
COMPLETE = True
EXTRA = {}
HREF = r"spca\.co\.il/adoptions/[^/]+/?$"


def name_fix(name):
    """A card says "Hello, I am <name>!"; keep the name."""
    return re.sub(r"^אני\s+|\s*שלום!?\s*$", "", name).strip(), ""


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="IL", org="SPCA Israel", place="Tel Aviv-Yafo", idp="il-spca", name_fix=name_fix)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
