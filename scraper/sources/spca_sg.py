"""Singapore: SPCA Singapore, animals for adoption.

The list can be asked for one kind of animal, 24 animals a page; a card shows photo, name, sex, breed, age, whether the animal
is for adoption or only for fostering, and its status: Available, Fostered (lives in a foster home, still for adoption) or
Reserved (left out). For dogs it also says whether they may live in a public housing flat (HDB).
"""
import re
import time

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.sources import cardlist
from scraper.species import OTHER, pick
from scraper.words import not_offered

NAME = "SPCA Singapore（新加坡）"
URL = "https://spca.org.sg/services/adoption/"
COMPLETE = True
EXTRA = {}
WANTED = pick((("dog", ""),), (("cats", ""),), (("rabbit", "rabbit"), ("guinea-pig", "guinea_pig"), ("hamster", "hamster"), ("terrapin", "turtle")))
PAGE = URL + "?sam_type={kind}&sam_sort=name&paged={n}"
STILL_OFFERED = {"available", "fostered"}
SEX = {"male": "公", "female": "母"}


def list_cards(html_text, base, given=""):
    """(the animals of one list page that are offered, number of all cards on it)"""
    out, cards = [], BeautifulSoup(html_text, "lxml").select(".sam-animal-card")
    for card in cards:
        a = card.find("a", href=True)
        name = card.select_one(".sam-animal-name")
        labels = {clean(x.get_text(" ")).lower() for x in card.select(".sam-status-badge")}
        if a is None or name is None or not card.select_one(".sam-badge-adoption") or not labels or labels - STILL_OFFERED:
            continue
        rec = {"id": "sg-spca-" + a["href"].rstrip("/").rsplit("/", 1)[1], "cc": "SG", "name": clean(name.get_text(" "))[:60], "breed": "",
               "sex": "未標示", "age": "", "place": "Singapore", "org": "SPCA Singapore", "status": "listed",
               "photo": cardlist.photo_of({"node": card, "img": (card.img or {}).get("src")}, base), "link": a["href"], "note": ""}
        for x in card.select(".sam-animal-meta span"):
            t = clean(x.get_text(" "))
            word = re.sub(r"^\W+", "", t)
            if word.lower() in SEX:
                rec["sex"] = SEX[word.lower()]
            elif t.startswith("🐾"):
                rec["breed"] = word
            elif t.startswith("🎂"):
                rec["age"] = word
            elif word.startswith("HDB"):
                rec["note"] = word
        if OTHER:
            rec["kind"] = kinds.kind_of([rec["breed"], rec["name"]], given, rec["breed"])
        if not not_offered(rec["name"]):
            out.append(rec)
    return out, len(cards)


def fetch(f):
    recs, listed = {}, 0
    for kind, given in WANTED:
        for n in range(1, 41):
            for wait in (30, 0):
                r = f.get(PAGE.format(kind=kind, n=n), timeout=60)
                r.raise_for_status()
                part, cards = list_cards(r.text, r.url, given)
                if cards or n > 1 or OTHER or not wait:
                    break
                time.sleep(wait)  # now and then the site answers with a list without animals (seen on 2026-12-24)
            listed += cards
            recs.update({x["id"]: x for x in part if x["id"] not in recs})
            if cards < 24:
                break
    EXTRA["listed"] = listed
    if not listed and not OTHER:
        raise RuntimeError("no animals parsed; the page says: " + clean(BeautifulSoup(r.text, "lxml").get_text(" "))[:160])
    return list(recs.values())
