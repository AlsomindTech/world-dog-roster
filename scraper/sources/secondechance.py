"""France: Seconde Chance, where French shelters and rescue groups post their animals themselves; dogs only.

The list filtered to dogs (species 1) is split into pages; each card links to the dog's page on the site,
which the shelter that posted it keeps. Since 2026-12-30 the site answers visitors from outside France with "Accès restreint": it is
asked once a day whether it is open again, and is not read in any other way.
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
# the rest of the card: "Chien Urgent REX BERGER BELGE · Mâle · 2 ans ... (21) Enfants Chiens Chats" (lives well with ...)
CARD = re.compile(r"^\S+(?:\s+d.Inde)?\s+(?P<urgent>Urgent\s+)?(?P<name>.+?)\s*(?:·\s*)?(?:\b(?:Mâle|Femelle)\b|\b\d+\s+(?:an|mois|semaine))", re.S)
LIVES_WITH = (("Enfants", "可與小孩同住"), ("Chiens", "可與狗同住"), ("Chats", "可與貓同住"))
TEXTS = {}


def about(rec, text):
    """The breed and what the card says besides the facts, in fixed words that need no translation."""
    c = CARD.search(text)
    head = c.group("name").strip() if c else ""
    if head.lower().startswith(rec["name"].lower()):
        breed = head[len(rec["name"]):].strip(" -·")
        if breed and breed.lower() not in ("inconnu", "inconnue", "autre", "chien", "chat"):
            rec["breed"] = breed.capitalize()[:60]
    tail = text.rsplit(")", 1)[-1] if ")" in text else ""
    rec["note"] = "｜".join((["緊急"] if c and c.group("urgent") else []) + [zh for word, zh in LIVES_WITH if re.search(rf"\b{word}\b", tail)])


def remember(card):
    TEXTS[card["link"]] = card.get("text") or ""
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, cc="FR", org='Seconde Chance（收容所刊登）', place='France', idp="fr-secondechance", keep=remember, max_pages=pick(80, 500, 80))
    for r in recs:
        r["name"] = re.sub(r"^\[à l.adoption\]\s*", "", r["name"], flags=re.I) or r["name"]
        m = WHO.search(TEXTS.get(r["link"], ""))
        if m:
            r["org"] = m.group(1).strip()[:80]
            r["place"] = f"France ({m.group(2)})"
        about(r, TEXTS.get(r["link"], ""))
    EXTRA["pages"] = pages
    if not recs and f.page is not None and "Accès restreint" in f.page.text:
        raise PermissionError("the site lets only visitors from France in; will look again next run")
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
