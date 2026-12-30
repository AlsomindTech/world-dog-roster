"""Japan: Okinawa Prefecture Animal Protection Centre (沖縄県動物愛護管理センター), dogs and cats looking for new owners.

A card has a day, a name and sometimes the building or programme the animal is in; its other facts stand on its own page. Cards
that say someone has already asked for the animal (譲渡希望者あり) are left out.
"""
import re

from scraper import headings
from scraper.sources import cardlist
from scraper.species import pick

NAME = "沖縄県動物愛護管理センター（日本 沖繩縣）"
URL = "https://www.aniwel-pref.okinawa/animals/transfer/" + pick("dogs", "cats")
COMPLETE = True
EXTRA = {}
HREF = r"/animals/transfer_view/\d+$"


def in_list(card):
    """The side list of the newest animals (of every kind) has small pictures; the list itself has large ones."""
    return "thumbnail_large_image" in (card.get("img") or "")


def name_fix(name):
    name = re.sub(r"\s*20\d\d年\d{1,2}月\d{1,2}日\s*", " ", name).strip()  # the day it was put on the list
    return re.sub(r"^(?:NEW\s*|推進棟\s*|成犬譲渡促進プログラム\s*)+", "", name, flags=re.I).strip() or name, ""  # where it lives, the programme it is in


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="JP", org="沖縄県動物愛護管理センター", place="沖縄県", idp="jp-okinawa", name_fix=name_fix, keep=in_list, all_dogs=True)
    for r in recs:
        m = re.search(r"(20\d\d)年(\d{1,2})月(\d{1,2})日", r["note"])
        if m:
            r["since"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        r["note"] = ""  # nothing else stands on the card
    EXTRA.update(pages=pages, own_pages_not_read=headings.fill_ja(f, recs))
    if not recs:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
