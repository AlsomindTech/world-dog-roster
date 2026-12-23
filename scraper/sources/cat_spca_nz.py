"""New Zealand: SPCA New Zealand, cats and kittens for adoption at its centres.

Cards like "Kittens available for adoption - Hamilton" are notices, not one cat, and are left out.

Cats only: read in the cat run (see species.py).
"""
from scraper.sources import cardlist

NAME = "SPCA New Zealand（紐西蘭）"
URL = "https://www.spca.nz/adopt?species=cats"
COMPLETE = True
EXTRA = {}
HREF = r"spca\.nz/adopt/animal/\d+/(?:cat|kitten)-(?!kittens?-available)[^/?]+"
PAGE = "https://www.spca.nz/adopt?species=cats&pageNum={n}"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=60, cc="NZ", org="SPCA New Zealand", place="New Zealand", idp="nz-spca")
    for r in recs:  # the number is in the address: /adopt/animal/657263/cat-rio-taupo
        r["id"] = "nz-spca-" + r["link"].split("/adopt/animal/")[1].split("/")[0]
        r["link"] = r["link"].split("?")[0]
        town = r["note"].replace("Long-stay resident", "").split()
        slug = r["link"].rsplit("-", 1)[-1]
        r["place"] = town[-1] if town and town[-1].lower() == slug.lower() else slug.title()
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
