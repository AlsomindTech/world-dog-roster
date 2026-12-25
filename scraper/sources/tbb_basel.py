"""Switzerland: Stiftung TBB Schweiz (Tierheim an der Birs, Basel), animals looking for a home: dogs, cats, and birds, rabbits,
rodents and reptiles.

One list page per animal group. Each card carries the animal's facts as data (name, sex, breed, age, size, day it came in);
two animals that are given away only together each have a card that also links to the other one. Cards marked "reserviert",
"platziert" (placed) or "Hat Interessenten" (somebody is interested) are left out.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick
from scraper.words import not_offered

NAME = "Stiftung TBB Schweiz（瑞士 巴塞爾）"
LISTS_AT = "https://www.tbb.ch/tierheim/tiervermittlung/tiervermittlung-"
URL = pick(LISTS_AT + "hunde/", LISTS_AT + "katzen/",
           lists((LISTS_AT + "voegel/", "bird"), (LISTS_AT + "hasenartige/", "rabbit"), (LISTS_AT + "nagetiere/", "small"), (LISTS_AT + "reptilien/", "reptile")))
COMPLETE = True
EXTRA = {}
SEX = {"m": "公", "w": "母"}
SIZE = {"klein": "S", "mittel": "M", "gross": "L", "groß": "L", "sehr gross": "XL"}


def parse(html_text, base, about=""):
    out, taken = [], 0
    for card in BeautifulSoup(html_text, "lxml").select(".tbb-animal-card[data-main-link]"):
        v = {k: clean(card.get("data-main-" + k)) for k in ("name", "g", "r", "a", "s", "d", "img", "link")}
        text = clean(card.get_text(" "))
        if not v["link"] or not v["name"]:
            continue
        if not_offered(v["name"], text) or re.search(r"\bplatziert\b", text, re.I):
            taken += 1
            continue
        link = urljoin(base, v["link"])
        rec = {"id": "ch-tbb-" + re.sub(r"[^0-9A-Za-z]+", "-", link.rstrip("/").rsplit("/", 1)[-1])[:60].strip("-"), "cc": "CH",
               "name": v["name"][:60], "breed": v["r"][:60], "sex": SEX.get(v["g"][:1].lower(), "未標示"),
               "age": "" if v["a"] in ("", "Unbekannt") else v["a"], "place": "Basel", "org": "Stiftung TBB Schweiz", "status": "listed",
               "photo": urljoin(base, v["img"]) if v["img"] else "", "link": link, "note": "只能成對領養" if re.search(r"\bNur mit:", text) else "", "since": cardlist.iso(v["d"]) if v["d"] else ""}
        if v["s"].lower() in SIZE:
            rec["size"] = SIZE[v["s"].lower()]
        if OTHER:
            rec["kind"] = kinds.kind_of([v["r"], v["name"]], about, v["r"])
        out.append(rec)
    return out, taken


def fetch(f):
    recs, taken = [], 0
    for url, about in [(u, a) for u, a, _ in URL.lists] if OTHER else [(URL, "")]:
        r = f.get(url, timeout=60)
        r.raise_for_status()
        part, no = parse(r.text, r.url, about)
        EXTRA[url[len(LISTS_AT):].strip("/")] = len(part)
        recs += part
        taken += no
    EXTRA["taken"] = taken
    if not recs and not OTHER:
        raise RuntimeError("no animals parsed")
    return recs
