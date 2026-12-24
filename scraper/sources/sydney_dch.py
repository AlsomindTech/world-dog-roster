"""Australia: Sydney Dogs and Cats Home, dogs for adoption.

One list page with dogs and cats; each card says its species (data-species), only dogs are read.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = 'Sydney Dogs and Cats Home（澳洲 雪梨）'
URL = 'https://sydneydogsandcatshome.org/adopt/'
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both
HREF = r"sydneydogsandcatshome\.org/animal/[^/]+/?$"
NAME_FIX = lambda n: (re.sub(r'\*[^*]*\*', '', n).strip(), '')


def dog_card(card):
    """The card's own label says dog (data-species="dog"); cats are on the same page."""
    node = card.get("node")
    if node is None:
        return False
    a = node if node.name == "a" and node.get("data-species") else node.find(attrs={"data-species": True})
    if OTHER:
        return a is not None and a.get("data-species") not in ("dog", "cat", "")
    return a is not None and a.get("data-species") == pick("dog", "cat")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="AU", org='Sydney Dogs and Cats Home', place='Sydney', idp="au-sdch", name_fix=NAME_FIX, keep=dog_card)
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
