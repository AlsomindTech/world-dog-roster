"""Taiwan: 金汪汪流浪動物家園 (CAWIA, New Taipei). Dogs waiting for adoption; dogs looking for sponsors go to the help list."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean

NAME = "金汪汪流浪動物家園（新北三芝）"
URL = "https://www.cawia.org/component/zoo/advanced-search/23.html?Itemid=212"
SPONSOR = "https://www.cawia.org/component/zoo/advanced-search/22.html?Itemid=211"
COMPLETE = True
EXTRA = {}


def parse(html_text, base, kind):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for card in soup.select("div.teaser-item"):
        a = card.select_one("a[href*='/dog/']")
        img = card.select_one("img[src*='/media/zoo/']")
        if not a or not img:
            continue
        link = urljoin(base, a["href"])
        meta = [clean(li.get_text()) for li in card.select("li.element")]
        num = next((x.lstrip("# ").strip() for x in meta if x.startswith("#")), "")
        sex = next((x for x in meta if x in ("公", "母")), "")
        age = next((x for x in meta if "歲" in x), "")
        name = clean(a.get("title") or a.get_text())
        rec = {"id": f"tw-cawia-{num or link.rsplit('/', 1)[-1]}", "cc": "TW", "name": name[:60], "breed": "",
               "sex": sex, "age": age, "place": "新北市三芝", "org": "金汪汪流浪動物家園", "status": "listed",
               "photo": urljoin(base, img["src"]), "link": link, "note": ""}
        if kind == "help":
            rec.update({"id": rec["id"] + "-sponsor", "status": "help", "list": "help",
                        "note": "園區長住狗，徵求每月助養（您認我養）"})
        out.append(rec)
    return out


def _read(f, url, kind):
    recs, seen = [], set()
    for page in range(1, 40):
        r = f.get(url if page == 1 else f"{url}&page={page}", timeout=60)
        r.raise_for_status()
        got = [x for x in parse(r.text, r.url, kind) if x["id"] not in seen]
        if not got:
            break
        for x in got:
            seen.add(x["id"])
            recs.append(x)
    return recs


def fetch(f):
    adopt = _read(f, URL, "adopt")
    help_ = _read(f, SPONSOR, "help")
    names = {x["name"] for x in adopt}
    help_ = [x for x in help_ if x["name"] not in names]  # a dog open for adoption stays in the adoption list only
    EXTRA.update({"adopt": len(adopt), "sponsor": len(help_)})
    if not adopt:
        raise RuntimeError("no dogs parsed")
    return adopt + help_
