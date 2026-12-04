"""Hungary: Rex Kutyaotthon Alapítvány (Rex Dog Home Foundation, Budapest), dogs for adoption.

One list page; each card links to the dog's own page and shows its photo, name, birthday and sex.
"""
from scraper.sources import cardlist

NAME = "Rex Kutyaotthon Alapítvány（匈牙利 布達佩斯）"
URL = "https://rex.hu/hu/orokbefogadas/"
COMPLETE = True
EXTRA = {}
HREF = r"rex\.hu/hu/orokbefogadas/reszletek/[^/]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="HU", org="Rex Kutyaotthon Alapítvány", place="Budapest",
                                      idp="hu-rex", date_is_born=True)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
