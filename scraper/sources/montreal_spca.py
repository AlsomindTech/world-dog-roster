"""Canada: Montreal SPCA, animals for adoption at the shelter or in foster homes: dogs, cats, and rabbits, birds and small animals.

One list page per animal group; each card links to the animal's own page and shows photo, name, breed, age group, sex and size.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "Montreal SPCA（加拿大 蒙特婁）"
LISTS_AT = "https://www.spca.com/en/adoption/"
URL = pick(LISTS_AT + "dogs-for-adoption/", LISTS_AT + "cats-for-adoption/",
           lists((LISTS_AT + "rabbits-for-adoption/", "rabbit"), (LISTS_AT + "birds-for-adoption/", "bird"), (LISTS_AT + "small-animals-for-adoption/", "small")))
COMPLETE = True
EXTRA = {}
HREF = r"spca\.com/en/animal/[^/]+/?$"
TEXTS = {}


def remember(card):
    TEXTS[card["link"]] = card.get("text") or ""
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CA", org="Montreal SPCA", place="Montréal", idp="ca-mtlspca", keep=remember)
    for r in recs:  # the shelter's number ends the address; the card reads "Coco Rabbit ● Young ● Female ● S"
        num = re.search(r"-(\d{6,})/?$", r["link"])
        if num:
            r["id"], r["ref"] = "ca-mtlspca-" + num.group(1), num.group(1)
        parts = [x.strip() for x in TEXTS.get(r["link"], "").split("●")]
        if len(parts) >= 3:
            breed = parts[0].split(r["name"], 1)[-1].strip()
            r["breed"] = "" if breed in ("Dog", "Cat", "Small&Furry") else breed[:60]
            r["age"] = parts[1] if parts[1] in ("Baby", "Young", "Adult", "Senior") else r["age"]
            if parts[-1] in ("S", "M", "L", "XL"):
                r["size"] = parts[-1]
    EXTRA["pages"] = pages
    if not recs and not OTHER:
        raise RuntimeError("no animals parsed")
    return recs
