"""Germany: Bremer Tierschutzverein (Tierheim Bremen), dogs for adoption (animal kind 0 = dogs).

One list page; each card links to the animal's own page and shows its photo, name and breed.
"""
from scraper.sources import cardlist

NAME = "Bremer Tierschutzverein（德國 不來梅）"
URL = "https://www.bremer-tierschutzverein.de/tiervermittlung/unsere-tiere/tierart/0.html?cHash=48bc417f50ecd37e077215dcc36fea22"
COMPLETE = True
EXTRA = {}
HREF = r"/tiervermittlung/tiere/\d+\.html"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="DE", org="Bremer Tierschutzverein", place="Bremen",
                                      idp="de-bremen")
    for r in recs:  # the animal's number is in its address: /tiervermittlung/tiere/1588.html
        r["id"] = "de-bremen-" + r["link"].split("/tiere/")[1].split(".")[0]
        if r["note"]:  # "Name Breed Kennenlernen": the breed is the words between the name and the button
            rest = r["note"].replace(r["name"], "", 1).replace("Kennenlernen", "").strip()
            if rest and len(rest) <= 40:
                r["breed"] = rest
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
