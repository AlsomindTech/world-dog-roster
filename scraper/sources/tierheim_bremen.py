"""Germany: Bremer Tierschutzverein (Tierheim Bremen), dogs for adoption (animal kind 0 = dogs).

One list page; each card links to the animal's own page and shows its photo, name and breed.
The list shows a made-over copy of each photo (/fileadmin/_processed_/.../csm_9101-bild1_<code>.png) whose name
changes when the site makes it again: an address read in the morning answered 404 an hour later (4 December 2026).
The dog's own page shows the original, /fileadmin/imported_images/9101-bild1.png, which keeps its name; that is used.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

MADE_OVER = re.compile(r"/fileadmin/_processed_/[0-9a-f]/[0-9a-f]/csm_(.+?)_[0-9a-f]{10}(\.\w+)$")

NAME = "Bremer Tierschutzverein（德國 不來梅）"
URL = "https://www.bremer-tierschutzverein.de/tiervermittlung/unsere-tiere/tierart/" + pick(
    "0.html?cHash=48bc417f50ecd37e077215dcc36fea22", "1.html?cHash=1a540fb478897f8fdfe67bf9980317db")
COMPLETE = True
EXTRA = {}
HREF = r"/tiervermittlung/tiere/\d+\.html"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org="Bremer Tierschutzverein", place="Bremen",
                                      idp="de-bremen")
    for r in recs:  # the animal's number is in its address: /tiervermittlung/tiere/1588.html
        r["id"] = "de-bremen-" + r["link"].split("/tiere/")[1].split(".")[0]
        r["photo"] = MADE_OVER.sub(r"/fileadmin/imported_images/\1\2", r["photo"])
        if r["note"]:  # "Name Breed Kennenlernen": the breed is the words between the name and the button
            rest = r["note"].replace(r["name"], "", 1).replace("Kennenlernen", "").strip()
            if rest and len(rest) <= 40:
                r["breed"] = rest
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
