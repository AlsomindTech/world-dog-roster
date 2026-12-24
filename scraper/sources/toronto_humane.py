"""Canada: Toronto Humane Society, dogs for adoption.

One list page of dogs; each card links to the dog's page (?ID=...) and shows photo, name, sex, breed and age.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = 'Toronto Humane Society（加拿大 多倫多）'
URL = pick('https://www.torontohumanesociety.com/dog-adopt-process/',
           'https://www.torontohumanesociety.com/adoption-and-rehoming/adopt/cats/',
           'https://www.torontohumanesociety.com/smallpet-adopt-process/')
COMPLETE = True
EXTRA = {}
HREF = r"torontohumanesociety\.com/pets-details/\?ID=\d+$"


def plain_breed(text):
    """The shelter's system writes first and second breed with a comma: "German Shepherd,Mix", "American,American", "Rat,"."""
    first, _, second = re.sub(r",\s*(?:Large|Medium|Small)\s*\([^)]*\)", "", text).replace("Retriever, Labrador", "Labrador Retriever").rpartition(",")
    first, second = first.strip(" ,"), second.strip()
    if not first or first == second or not second:
        return first or second
    return first if first == "Mixed Breed" else f"{first} mix" if second == "Mix" else f"{first}, {second}"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="CA", org='Toronto Humane Society', place='Toronto', idp="ca-ths", key_from_query=True)
    for r in recs:
        r["breed"] = plain_breed(r["breed"])
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
