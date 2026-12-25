"""Poland: Schronisko na Paluchu (the City of Warsaw's shelter), dogs for adoption.

The site has the whole dog list on one page, and the same list split by sex (plec-samica, plec-samiec),
which is how sex is known. The name on a card is "Name – number".
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = "Schronisko na Paluchu（波蘭 華沙）"
URL = pick("https://napaluchu.waw.pl/zwierzeta/psy-do-adopcji/",
           "https://napaluchu.waw.pl/zwierzeta/koty-do-adopcji/")
COMPLETE = True
OWN_PAGES = True  # the list also holds animals whose own page says "Nie do adopcji" (not for adoption)
EXTRA = {}
HREF = r"napaluchu\.waw\.pl/animal/[^/]+/?$"
BY_SEX = (("母", URL + "plec-samica/"), ("公", URL + "plec-samiec/"))


def split_number(name):
    name = re.sub(r"^Do pilnej adopcji\s+", "", name)  # "for urgent adoption" stands before the name
    m = re.match(r"^(.*?)\s*[–-]\s*(\d{3,4}/\d{2})$", name)
    return (m.group(1).strip(), m.group(2)) if m else (name, "")


def fetch(f):
    kw = dict(cc="PL", org="Schronisko na Paluchu", place="Warszawa", idp="pl-paluch", name_fix=split_number)
    recs, _ = cardlist.read_pages(f, URL, HREF, **kw)
    sex = {}
    for value, url in BY_SEX:
        try:
            part, _ = cardlist.read_pages(f, url, HREF, **kw)
        except Exception:
            continue
        for r in part:
            sex[r["link"]] = value
    for r in recs:
        r["sex"] = sex.get(r["link"], r["sex"])
    EXTRA["with_sex"] = sum(1 for r in recs if r["link"] in sex)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
