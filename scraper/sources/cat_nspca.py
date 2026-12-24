"""Ireland: NSPCA (National Society for the Prevention of Cruelty to Animals, Dublin), cats for adoption, and in the run
for other animals its small animals, horses and donkeys, and farm animals (see species.py). Not read for dogs.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "NSPCA（愛爾蘭 都柏林）"
HOME = "https://nspca.ie/adopt-a-pet/"
URL = pick(None, HOME + "adopt-a-cat/", lists(HOME + "adopt-a-small-animal/", (HOME + "adopt-a-equine/", "horse"), HOME + "adopt-a-farm-animal/"))
COMPLETE = True
EXTRA = {}
HREF = r"nspca\.ie/pet/(?!outdoor-stable-cats|barn-cats|christmas-)[^/]+/?$"  # the names left out are notices, not one animal
FOSTER = lambda n: (re.sub(r"^\(On Christmas Foster\)\s*", "", n), "")  # with a family over Christmas, still for adoption


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="IE", org="NSPCA", place="Dublin", idp="ie-nspca", name_fix=FOSTER if OTHER else None)
    if OTHER:
        for r in recs:  # the card ends with the centre: Dublin, Longford or Cork
            r["place"] = next((x for x in ("Longford", "Cork") if r["note"].endswith(x)), "Dublin")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no cats parsed")
    return recs
