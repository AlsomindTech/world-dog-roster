"""Japan: Asahikawa City Animal Protection Centre (旭川市動物愛護センター あにまある), dogs and cats looking for new owners, and in the
run for other animals its list of other animals (see species.py). A card reads "猫No.10 黒 ♂ 雑種 猫エイズ".
"""
import re

from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "旭川市動物愛護センター あにまある（日本 北海道旭川）"
URL = "https://www.douaicenter.jp/animal/list/transfer/" + pick("dog", "cat", "other")
COMPLETE = True
EXTRA = {}
HREF = r"douaicenter\.jp/animal/\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="JP", org="旭川市動物愛護センター あにまある", place="北海道旭川市", idp="jp-asahikawa", all_dogs=True)
    EXTRA["pages"] = pages
    for r in recs:
        m = re.match(re.escape(r["name"]) + r"\s+(\S{1,12})\s*[♂♀]\s*(\S{1,20})?\s*(.*)$", r["note"])
        if m:
            r["color"], r["breed"], r["note"] = m.group(1), r["breed"] or m.group(2) or "", m.group(3).strip(" ()（）")
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
