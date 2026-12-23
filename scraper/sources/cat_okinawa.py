"""Japan: Okinawa Prefecture Animal Protection Centre (沖縄県動物愛護管理センター), cats looking for new owners.

Cards that say someone has already asked for the cat (譲渡希望者あり) are left out.

Cats only: read in the cat run (see species.py).
"""
import re

from scraper.sources import cardlist

NAME = "沖縄県動物愛護管理センター（日本 沖繩縣）"
URL = "https://www.aniwel-pref.okinawa/animals/transfer/cats"
COMPLETE = True
EXTRA = {}
HREF = r"/animals/transfer_view/\d+$"


def in_list(card):
    """The side list of the newest animals (dogs too) has small pictures; the cat list has large ones."""
    return "thumbnail_large_image" in (card.get("img") or "")


def name_fix(name):
    return re.sub(r"^(?:20\d\d年\d{1,2}月\d{1,2}日\s*)?(?:推進棟\s*)?", "", name).strip(), ""


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="JP", org="沖縄県動物愛護管理センター", place="沖縄県", idp="jp-okinawa", name_fix=name_fix, keep=in_list)
    for r in recs:
        m = re.search(r"(20\d\d)年(\d{1,2})月(\d{1,2})日", r["note"])
        if m:
            r["since"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no cats parsed")
    return recs
