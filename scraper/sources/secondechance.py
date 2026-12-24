"""France: Seconde Chance, where French shelters and rescue groups post their animals themselves; dogs only.

The list filtered to dogs (species 1) is split into pages; each card links to the dog's page on the site,
which the shelter that posted it keeps.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = 'Seconde Chance（法國，各收容所與救援團體自己刊登）'
URL = pick('https://www.secondechance.org/adoption?species%5B0%5D=1',
           'https://www.secondechance.org/adoption?species%5B0%5D=2',
           lists(*(('https://www.secondechance.org/adoption?species%5B0%5D=' + n, about, 'https://www.secondechance.org/adoption?species%5B0%5D=' + n + '&page={n}')
                   for n, about in (('3', 'rabbit'), ('5', 'small'), ('4', 'bird')))))
COMPLETE = True
EXTRA = {}
HREF = pick(r"secondechance\.org/animal/chien-[^/?#]+-\d+$",
            r"secondechance\.org/animal/[^/?#]+-\d+$",
            r"secondechance\.org/animal/(?!chien-|chat-)[^/?#]+-\d+$")
PAGE_URL = pick('https://www.secondechance.org/adoption?species%5B0%5D=1&page={n}',
                'https://www.secondechance.org/adoption?species%5B0%5D=2&page={n}')

# the shelter or group that posted the dog: the card ends with its name and department number after the age,
# e.g. "... · Femelle · 1 an et 7 mois The Eyes of Hope (21)"
WHO = re.compile(r"·\s*\d+\s*(?:ans?|mois|semaines?)(?:\s+et\s+\d+\s*mois)?\s+(.+?)\s*\((\d{2,3}[AB]?)\)")
TEXTS = {}


def remember(card):
    TEXTS[card["link"]] = card.get("text") or ""
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="FR", org='Seconde Chance（收容所刊登）', place='France', idp="fr-secondechance", keep=remember, max_pages=pick(80, 500, 80))
    for r in recs:
        m = WHO.search(TEXTS.get(r["link"], ""))
        if m:
            r["org"] = m.group(1).strip()[:80]
            r["place"] = f"France ({m.group(2)})"
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
