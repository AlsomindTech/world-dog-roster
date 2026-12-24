"""Canada: Montreal SPCA, animals for adoption at the shelter or in foster homes: dogs, cats, and rabbits, birds and small animals.

One list page per animal group; each card links to the animal's own page and shows photo, name, breed, age group, sex and size.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "Montreal SPCA（加拿大 蒙特婁）"
LIST = "https://www.spca.com/en/adoption/"
URL = pick(LIST + "dogs-for-adoption/", LIST + "cats-for-adoption/",
           lists((LIST + "rabbits-for-adoption/", "rabbit"), (LIST + "birds-for-adoption/", "bird"), (LIST + "small-animals-for-adoption/", "small")))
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
            if breed and breed != "Small&Furry":
                r["breed"] = breed[:60]
            r["age"] = {"Baby": "Baby", "Young": "Young", "Adult": "Adult", "Senior": "Senior"}.get(parts[1], r["age"])
            if parts[-1] in ("S", "M", "L", "XL"):
                r["size"] = parts[-1]
    EXTRA["pages"] = pages
    if not recs and not OTHER:
        raise RuntimeError("no animals parsed")
    return recs
