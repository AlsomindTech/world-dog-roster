"""Japan: Asahikawa City Animal Protection Centre (旭川市動物愛護センター あにまある), cats looking for new owners, and in the
run for other animals its list of other animals (see species.py). Not read for dogs.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "旭川市動物愛護センター あにまある（日本 北海道旭川）"
URL = "https://www.douaicenter.jp/animal/list/transfer/" + pick("dog", "cat", "other")
COMPLETE = True
EXTRA = {}
HREF = r"douaicenter\.jp/animal/\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="JP", org="旭川市動物愛護センター あにまある", place="北海道旭川市", idp="jp-asahikawa")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no cats parsed")
    return recs
