"""Sweden: Hundstallet (Stockholm), dogs looking for a new home.

One list page; each card links to the dog's own page. The picture is loaded by the page itself from
data-prefix + data-file under the site's upload folder.
"""
from scraper.sources import cardlist

NAME = "Hundstallet（瑞典 斯德哥爾摩）"
URL = "https://hundstallet.se/hundar/"
COMPLETE = True
EXTRA = {}
HREF = r"hundstallet\.se/hundar/(?!raser/|omplacera-din-hund/)[^/]+/?$"
UPLOADS = "https://hundstallet.se/wp-content/uploads/se"


def picture(card):
    node = card.get("node")
    img = node.find("img", attrs={"data-file": True}) if node is not None else None
    if img is None:
        return ""
    return (UPLOADS + (img.get("data-prefix") or "/") + img["data-file"]).replace(" ", "%20")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="SE", org="Hundstallet", place="Stockholm", idp="se-hundstallet",
                                      photo_from=picture)
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
