"""Canada: Ottawa Humane Society, small animals and birds for adoption.

One list page; each card has a headline ("The Playful Bestie"), the animal's name and a few sentences; the address of the
animal's own page ends with its name and number (.../flareon-a273842/).
"""
import re

from scraper.sources import cardlist

NAME = "Ottawa Humane Society（加拿大 渥太華）"
URL = "https://www.ottawahumane.ca/adopt/small-animals-birds-for-adoption/"
COMPLETE = True
EXTRA = {}
HREF = r"ottawahumane\.ca/adopt/small-animals-birds-for-adoption/[^/]+-a\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CA", org="Ottawa Humane Society", place="Ottawa", idp="ca-ottawa")
    for r in recs:
        m = re.search(r"/([^/]+)-(a\d+)/?$", r["link"])
        r["name"], r["ref"], r["id"] = m.group(1).replace("-", " ").title(), m.group(2).upper(), "ca-ottawa-" + m.group(2)
    EXTRA["pages"] = pages
    return recs
