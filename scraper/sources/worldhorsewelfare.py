"""UK: World Horse Welfare, horses, ponies and donkeys looking for a new home (rehoming on loan) from its four farms.

Twenty horses a page (?page=2 ...); each card links to the horse's own page and shows photo, name, use, county, sex, age and height.
"""
import re

from scraper import kinds
from scraper.sources import cardlist

NAME = "World Horse Welfare（英國，馬匹救援）"
URL = "https://www.worldhorsewelfare.org/rehome/search"
COMPLETE = True
EXTRA = {}
HREF = r"worldhorsewelfare\.org/rehome/profile/\d+$"
CARD = re.compile(r"\b(?P<county>[A-Z][A-Za-z]+)\s+(?P<sex>Gelding|Mare|Stallion|Colt|Filly)\s+(?P<age>\d+ (?:years?|months?) old)")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=URL + "?page={n}", cc="GB", org="World Horse Welfare", place="United Kingdom",
                                      idp="gb-whw", given="horse")
    for r in recs:
        r["id"] = "gb-whw-" + r["link"].rsplit("/", 1)[1]
        m = CARD.search(r["note"])
        if m:
            r["place"] = m.group("county")
            r["sex"] = "母" if m.group("sex") in ("Mare", "Filly") else "公"
            r["age"] = m.group("age")
        r["kind"] = kinds.kind_of([r["note"]], "horse")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no horses parsed")
    return recs
