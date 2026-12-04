"""Japan: Peace Wanko Japan (ピースワンコ・ジャパン, Peace Winds Japan), rescued dogs looking for new families.

The list runs over many pages; a dog whose card is marked as having found a family (卒業) or as being
talked over with a family (相談中) is left out.
"""
import re

from scraper.sources import cardlist

NAME = "ピースワンコ・ジャパン（日本 廣島、東京等地）"
URL = "https://wanko-satooya.peace-winds.org/wanko/"
COMPLETE = True
EXTRA = {}
HREF = r"wanko-satooya\.peace-winds\.org/wanko/d-\d+/?$"
PAGE = "https://wanko-satooya.peace-winds.org/wanko/page/{n}/"
NOT_OFFERED = ("family", "soudan", "sotsugyo", "graduat")


def still_offered(card):
    node, up = card.get("node"), 0
    while node is not None and up < 3:
        classes = " ".join(node.get("class") or []) if hasattr(node, "get") else ""
        if any(x in classes for x in NOT_OFFERED):
            return False
        node, up = node.parent, up + 1
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=80, cc="JP", org="ピースワンコ・ジャパン",
                                      place="広島", idp="jp-peacewanko", keep=still_offered)
    EXTRA["pages"] = pages
    for r in recs:  # every card carries the same hidden status labels; they are not this dog's status
        r["note"] = re.sub(r"^(NEW\s*)?(卒業しました\s*)?(相談中\s*)?(トレーニング中\s*)?", "", r["note"]).strip()
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
