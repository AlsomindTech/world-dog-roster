"""Germany: Bremer Tierschutzverein (Tierheim Bremen), dogs for adoption (animal kind 0 = dogs).

One list page; each card links to the animal's own page and shows its photo, name and breed.
The list shows a made-over copy of each photo (/fileadmin/_processed_/.../csm_9101-bild1_<code>.png) whose name
changes when the site makes it again: an address read in the morning answered 404 an hour later (4 December 2026).
The dog's own page shows the original, /fileadmin/imported_images/9101-bild1.png, which keeps its name; that is used.
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

MADE_OVER = re.compile(r"/fileadmin/_processed_/[0-9a-f]/[0-9a-f]/csm_(.+?)_[0-9a-f]{10}(\.\w+)$")

NAME = "Bremer Tierschutzverein（德國 不來梅）"
LISTS_AT = "https://www.bremer-tierschutzverein.de/tiervermittlung/unsere-tiere/tierart/"
URL = pick(LISTS_AT + "0.html?cHash=48bc417f50ecd37e077215dcc36fea22", LISTS_AT + "1.html?cHash=1a540fb478897f8fdfe67bf9980317db",
           lists(LISTS_AT + "44.html?cHash=c594b13bdf6e17d59fef822870438397",  # Kleintiere
                 (LISTS_AT + "22.html?cHash=f1b874076f567e3633ba4e25431769e5", "bird"),
                 LISTS_AT + "33.html?cHash=a45ec2d2392d7ed0213a202cecc21cc2",  # Exoten und Fische
                 LISTS_AT + "2.html?cHash=b65432e7ce927d683bfdf4e5ddf61961"))  # Großtiere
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
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
