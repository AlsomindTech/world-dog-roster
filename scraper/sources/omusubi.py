"""Japan: OMUSUBI (お結び, run by PETOKOTO), where screened rescue groups (保護団体) post dogs looking for a home;
the dogs list only (保護犬一覧). Each dog's page on the site is kept by the group that posted it and shows its
status (里親募集中).

The list is split into pages (?page=2 ...). A card reads: [新着] breed, age / region, name, ♂ or ♀, a short line.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = "OMUSUBI お結び（日本，保護團體自己刊登，只取" + pick("狗", "貓") + "）"
URL = pick("https://omusubi.petokoto.com/search/type-dogs",
           "https://omusubi.petokoto.com/search/type-cats")
COMPLETE = True
EXTRA = {}
HREF = r"omusubi\.petokoto\.com/pets/\d+$"
PAGE_URL = pick("https://omusubi.petokoto.com/search/type-dogs?page={n}",
                "https://omusubi.petokoto.com/search/type-cats?page={n}")
CARD = re.compile(r"^(?:新着\s+)?(?P<breed>.+?)\s+(?P<age>年齢不明|(?:推定)?\d+(?:[～~\-]\d+)?(?:[歳才](?:\d+[ヶか]月)?|[ヶか]月))\s*/\s*"
                  r"(?P<region>\S+)\s+(?P<name>.+?)\s+(?P<sex>[♂♀])(?:\s+(?P<line>.*?))?\s*詳細を見る")
TEXTS = {}


def remember(card):
    TEXTS[card["link"]] = card.get("text") or ""
    return True


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE_URL, max_pages=150, cc="JP",
                                      org="OMUSUBI お結び（保護團體刊登）", place="日本", idp="jp-omusubi",
                                      keep=remember)
    out = []
    for r in recs:
        m = CARD.search(TEXTS.get(r["link"], ""))
        if not m:
            continue  # a card that does not read like a dog card is left out
        r["name"] = re.sub(r"【[^】]*】", "", m.group("name")).strip()[:40]  # drop notes like 【12/12譲渡会！】
        r["breed"] = m.group("breed").strip()
        r["age"] = "" if m.group("age") == "年齢不明" else m.group("age").replace("才", "歳").replace("か月", "ヶ月")
        r["sex"] = "公" if m.group("sex") == "♂" else "母"
        r["place"] = f"{m.group('region')}（日本）"
        r["note"] = (m.group("line") or "").strip()[:100]
        out.append(r)
    EXTRA["pages"] = pages
    EXTRA["cards_not_read"] = len(recs) - len(out)
    if not out:
        raise RuntimeError("no dogs parsed")
    return out
