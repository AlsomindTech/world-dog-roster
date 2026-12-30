"""Japan: Kochi Prefecture and Kochi City small animal centres (高知県中央・中村小動物管理センター), dogs and cats looking for new owners.

The two centres belong to the prefecture and the city; a company runs them on their behalf. One page holds all animals. Every
card has a sign (募集中 = looking for a home, 判定中 = still being assessed, 譲渡決定 = a home was found) and a table with number, name, kind and
sex; the rest stands on the animal's own page.
"""
import re
import unicodedata
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import headings
from scraper.common import clean, img_url
from scraper.species import CAT, pick

NAME = "高知県中央・中村小動物管理センター（日本 高知縣）"
URL = "https://kochi-apc.com/jouto/"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same page: read once for both


def tab_of(card):
    """The list that a card stands in: center_jouto_neko is the one of the cats."""
    return next((m.group(1) for x in card.select(".tab-list a[href]") if (m := re.search(r"maigojouto_cat=([\w-]+)", x["href"]))), "")


def kind_in(number):
    """dog or cat, as the control number says it: "25EDM260916" is a dog (D), "17HCF261106" a cat (C), M and F are the sex; "" when it does not."""
    m = re.search(r"[A-Z]([CD])[MFU]?\d", unicodedata.normalize("NFKC", number).upper())
    return {"C": "cat", "D": "dog"}[m.group(1)] if m else ""


def parse(html_text, base):
    out, seen, left_out = [], set(), {}
    all_cards = [c for c in BeautifulSoup(html_text, "lxml").select(".tab-animal-card") if c.select_one("a.animal-more[href]") is not None]
    cats = {c.select_one("a.animal-more[href]")["href"] for c in all_cards if tab_of(c) == "center_jouto_neko"}
    for card in all_cards:
        a = card.select_one("a.animal-more[href]")
        if a["href"] in seen or (a["href"] in cats) != CAT:  # the list named "dogs" holds the cats too: a dog is what is not in the list of cats
            continue
        seen.add(a["href"])
        sign = clean(card.select_one(".card-bosyu").get_text(" ")) if card.select_one(".card-bosyu") else ""
        if sign and "募集中" not in sign:
            left_out[sign] = left_out.get(sign, 0) + 1
            continue
        facts = {clean(th.get_text()): clean(th.find_next("td").get_text(" ")) for th in card.select("th") if th.find_next("td")}
        ref = unicodedata.normalize("NFKC", facts.get("管理番号", ""))
        if kind_in(ref) not in ("", pick("dog", "cat")):
            left_out["another kind by its number"] = left_out.get("another kind by its number", 0) + 1
            continue
        name, _, remark = facts.get("仮名", "").partition("※")  # "べティちゃん ※現在アシストファーム南国店にいます"
        name = name.strip()
        img = card.select_one(".card-img img")
        area = " ".join(clean(x.get_text()) for x in card.select(".tab-list > *"))
        day = re.search(r"更新日[：:]\s*(20\d\d-\d\d-\d\d)", card.get_text(" "))
        rec = {"id": "jp-kochi-" + (re.sub(r"\W+", "", ref).lower() or re.sub(r"\W+", "", a["href"])[-24:]), "cc": "JP", "name": (name or ref or pick("犬", "猫"))[:40],
               "breed": facts.get("種類", "")[:40], "sex": headings.sex_ja(facts.get("性別", "")), "age": "", "place": ("高知県 " + area.split(" ")[0]).strip()[:40],
               "org": "高知県中央・中村小動物管理センター", "status": "listed", "photo": urljoin(base, img_url(img, base)) if img is not None else "",
               "link": urljoin(base, a["href"]), "ref": ref, "note": remark.strip()[:100], "since": ""}
        if not name:
            rec["name_placeholder"] = True
        if day:
            rec["updated"] = day.group(1)
        out.append(rec)
    EXTRA["left_out"] = left_out
    return out


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs = parse(r.text, r.url)
    EXTRA["own_pages_not_read"] = headings.fill_ja(f, recs)
    if not recs:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
