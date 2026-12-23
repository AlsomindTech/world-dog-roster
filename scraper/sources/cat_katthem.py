"""Sweden: Stockholms Katthem (Stockholm cat home), cats that can be booked for a visit (Bokningsbar).

Cats only: read in the cat run (see species.py).
"""
from scraper.sources import cardlist

NAME = "Stockholms Katthem（瑞典 斯德哥爾摩）"
URL = "https://www.katthemmet.nu/katter"
COMPLETE = True
EXTRA = {}
HREF = r"katthemmet\.nu/katter/[^/]+/[^/?]+$"


def bookable(card):
    return "bokningsbar" in (card.get("text") or "").lower()


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="SE", org="Stockholms Katthem", place="Stockholm", idp="se-katthem", keep=bookable)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
