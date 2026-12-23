"""Japan: Hamamatsu City Animal Protection Education Centre (はままつ動物愛護教育センター), cats looking for new owners.

Cats only: read in the cat run (see species.py).
"""
from scraper.sources import cardlist

NAME = "浜松市動物愛護教育センター（日本 靜岡縣濱松）"
URL = "https://www.hama-aikyou.jp/jouto/cat/"
COMPLETE = True
EXTRA = {}
HREF = r"/jouto/cat/[^/]+/index\.html$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="JP", org="浜松市動物愛護教育センター", place="静岡県浜松市", idp="jp-hamamatsu")
    for r in recs:  # every address ends with index.html; the cat's part is the folder before it
        r["id"] = "jp-hamamatsu-" + r["link"].split("/jouto/cat/")[1].split("/")[0]
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
