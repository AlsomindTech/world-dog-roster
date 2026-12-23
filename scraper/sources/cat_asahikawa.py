"""Japan: Asahikawa City Animal Protection Centre (旭川市動物愛護センター あにまある), cats looking for new owners.

Cats only: read in the cat run (see species.py).
"""
from scraper.sources import cardlist

NAME = "旭川市動物愛護センター あにまある（日本 北海道旭川）"
URL = "https://www.douaicenter.jp/animal/list/transfer/cat"
COMPLETE = True
EXTRA = {}
HREF = r"douaicenter\.jp/animal/\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="JP", org="旭川市動物愛護センター あにまある", place="北海道旭川市", idp="jp-asahikawa")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
