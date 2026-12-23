"""Japan: Neco Republic (ネコリパブリック), rescued cats at its cat cafes and shelters.

Only cats marked 在籍ねこ (still with the group) are read.

Cats only: read in the cat run (see species.py).
"""
import re

from scraper.sources import cardlist

NAME = "ネコリパブリック（日本 岐阜、東京等地）"
URL = "https://www.neco-republic.jp/cat?cat_enrollment=enrollment"  # the site's own filter: cats still there
COMPLETE = True
EXTRA = {}
HREF = r"neco-republic\.jp/cat/\d+/?$"
PAGE = "https://www.neco-republic.jp/cat/page/{n}/?cat_enrollment=enrollment"


def still_here(card):
    return "在籍ねこ" in (card.get("text") or "")


def picture(card):
    node = card.get("node")
    el = node.find(attrs={"data-bg": True}) if node is not None else None
    return el["data-bg"] if el is not None else ""


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=150, cc="JP", org="ネコリパブリック", place="日本", idp="jp-necorepublic", keep=still_here,
                                      photo_from=picture)
    for r in recs:  # the name is written with its branch: ホク【飛騨】
        m = re.match(r"^(.*?)\s*【([^】]+)】", r["name"])
        if m:
            r["name"], r["place"] = m.group(1) or r["name"], f"{m.group(2)}（日本）"
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
