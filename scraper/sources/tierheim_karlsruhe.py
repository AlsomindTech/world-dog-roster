"""Germany: Tierheim Karlsruhe (Tierschutzverein Karlsruhe), dogs for adoption, at the shelter or in foster homes.

One list page; each card links to the dog's own page and shows photo, sex, birth date and breed.
The card's heading is "Steckbrief" (profile), so the name is the first word of the card instead.
"""
from scraper.sources import cardlist
from scraper.species import CAT, pick

NAME = "Tierheim Karlsruhe（德國 卡爾斯魯爾）"
URL = pick("https://www.tierheim-karlsruhe.de/hunde/",
           "https://www.tierheim-karlsruhe.de/katzen/")
COMPLETE = True
EXTRA = {}
HREF = pick(r"tierheim-karlsruhe\.de/tiere/hunde(-in-pflegestellen)?/[^/]+/?$",
            r"tierheim-karlsruhe\.de/tiere/katzen/[^/]+/?$")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org="Tierschutzverein Karlsruhe", place="Karlsruhe",
                                      idp="de-karlsruhe", date_is_born=True)
    for r in recs:
        if r["name"].lower() == "steckbrief":
            r["name"] = (r.get("note") or "").split(" Steckbrief")[0].strip()[:60] or r["name"]
        if CAT and (r["name"].startswith("(") or not r["name"]):  # "Billy und Monky (Freigang) Steckbrief ..."
            r["name"] = (r.get("note") or "").split("(")[0].strip()[:60] or r["name"]
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
