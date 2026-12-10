"""France: Seconde Chance, where French shelters and rescue groups post their animals themselves; dogs only.

The list filtered to dogs (species 1) is split into pages; each card links to the dog's page on the site,
which the shelter that posted it keeps.
"""
from scraper.sources import cardlist

NAME = 'Seconde Chance（法國，各收容所與救援團體自己刊登）'
URL = 'https://www.secondechance.org/adoption?species%5B0%5D=1'
COMPLETE = True
EXTRA = {}
HREF = r"secondechance\.org/animal/chien-[^/?#]+-\d+$"
PAGE_URL = 'https://www.secondechance.org/adoption?species%5B0%5D=1&page={n}'


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="FR", org='Seconde Chance（收容所刊登）', place='France', idp="fr-secondechance", max_pages=80)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
