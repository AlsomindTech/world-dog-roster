"""UK: Redwings Horse Sanctuary, rescued horses, ponies and donkeys looking for a guardian.

One list page; cards marked "Under negotiation" are left out, and so are the cards about how rehoming works.
"""
import re

from scraper.sources import cardlist

NAME = "Redwings Horse Sanctuary（英國，馬匹救援）"
URL = "https://www.redwings.org.uk/support-us/rehome-a-rescued-horse"
COMPLETE = True
EXTRA = {}
HREF = r"redwings\.org\.uk/support-us/rehome-a-rescued-horse/(?!how-|looking-|faq|apply|guardian)[^/?]+$"
MARE = re.compile(r"\b(?:mare|filly|she|her)\b", re.I)
GELDING = re.compile(r"\b(?:gelding|stallion|colt|boy|he|his)\b", re.I)


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org="Redwings Horse Sanctuary", place="Norfolk", idp="gb-redwings", given="horse",
                                      keep=lambda c: bool(cardlist.photo_of(c, URL)))
    for r in recs:
        m, g = MARE.search(r["note"]), GELDING.search(r["note"])
        if m or g:
            r["sex"] = "母" if m and (not g or m.start() < g.start()) else "公"
    EXTRA["pages"] = pages
    return recs
