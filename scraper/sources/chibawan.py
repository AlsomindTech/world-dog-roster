"""Japan: ちばわん (Chiba-wan, a volunteer group in Chiba and Tokyo), dogs looking for a family.

List pages of 30 dogs; each card links to the dog's own page and shows its photo, number, name, breed, sex and age.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = "ちばわん（日本 千葉）"
URL = pick("https://chibawan.net/dogdetailscat/dog/",
           "https://chibawan.net/catdetailscat/cat/")
PAGE = pick("https://chibawan.net/dogdetailscat/dog/page/{n}/",
            "https://chibawan.net/catdetailscat/cat/page/{n}/")
COMPLETE = True
EXTRA = {}
HREF = pick(r"chibawan\.net/dogdetails/[^/]+/?$",
            r"chibawan\.net/catdetails/[^/]+/?$")


def name_fix(name):
    """"No4848 くるみ" -> name くるみ, the group's number No4848. "Up!!" only marks a page updated lately."""
    name = re.sub(r"\s*Up!!\s*$", "", name)
    m = re.match(r"^No\.?\s*(\d+)\s+(.+)$", name)
    return (m.group(2).strip(), "No" + m.group(1)) if m else (name, "")


def has_photo(card):
    """The side list of pages updated lately repeats some dogs with a shortened name and no photo."""
    return bool(card.get("img"))


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=20, cc="JP", org="ちばわん", place="千葉",
                                      idp="jp-chibawan", name_fix=name_fix, keep=has_photo)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
