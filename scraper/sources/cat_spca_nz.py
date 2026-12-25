"""New Zealand: SPCA New Zealand, cats and kittens for adoption at its centres, and in the run for other animals its small
animals (rabbits, guinea pigs, mice, fish ...) and farm animals (see species.py). Not read for dogs.

Cards like "Kittens available for adoption - Hamilton" are notices, not one cat, and are left out.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "SPCA New Zealand（紐西蘭）"
HOME = "https://www.spca.nz/adopt?species="
URL = pick(None, HOME + "cats", lists((HOME + "small-animals", "", HOME + "small-animals&pageNum={n}"),
                                      (HOME + "farm-animals", "", HOME + "farm-animals&pageNum={n}")))
COMPLETE = True
EXTRA = {}
HREF = pick(None, r"spca\.nz/adopt/animal/\d+/(?:cat|kitten)-(?!kittens?-available)[^/?]+",
            r"spca\.nz/adopt/animal/\d+/(?!(?:cat|kitten|dog|puppy)-)[^/?]+")
PAGE = "https://www.spca.nz/adopt?species=cats&pageNum={n}"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=60, cc="NZ", org="SPCA New Zealand", place="New Zealand", idp="nz-spca")
    for r in recs:  # the number is in the address: /adopt/animal/657263/cat-rio-taupo
        r["id"] = "nz-spca-" + r["link"].split("/adopt/animal/")[1].split("/")[0]
        r["link"] = r["link"].split("?")[0]
        slug = r["link"].rsplit("-", 1)[-1]
        town = r["place"] if r["place"] != "New Zealand" else (r["note"].split() or [""])[-1]  # it ends the card's text
        r["place"] = town if town.lower().endswith(slug.lower()) else slug.title()
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no cats parsed")
    return recs
