"""Japan: Kochi Prefecture and Kochi City small animal centres (高知県中央・中村小動物管理センター), dogs and cats looking for new owners.

The two centres belong to the prefecture and the city; a company runs them on their behalf. One page holds all animals. Every
card has a sign (募集中 = looking for a home, 判定中 = still being assessed, 譲渡決定 = a home was found) and a table with number, name, kind and
sex; the rest stands on the animal's own page.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import headings
from scraper.common import clean, img_url
from scraper.species import pick

NAME = "高知県中央・中村小動物管理センター（日本 高知縣）"
URL = "https://kochi-apc.com/jouto/"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same page: read once for both


def parse(html_text, base):
    out, seen, left_out = [], set(), {}
    for card in BeautifulSoup(html_text, "lxml").select(".tab-animal-card"):
        a = card.select_one("a.animal-more[href]")
        kinds = {m.group(1) for x in card.select(".tab-list a[href]") if (m := re.search(r"maigojouto_cat=([\w-]+)", x["href"]))}
        if a is None or pick("center_jouto_inu", "center_jouto_neko") not in kinds or a["href"] in seen:
            continue
        seen.add(a["href"])
        sign = clean(card.select_one(".card-bosyu").get_text(" ")) if card.select_one(".card-bosyu") else ""
        if sign and "募集中" not in sign:
            left_out[sign] = left_out.get(sign, 0) + 1
            continue
        facts = {clean(th.get_text()): clean(th.find_next("td").get_text(" ")) for th in card.select("th") if th.find_next("td")}
        ref = facts.get("管理番号", "")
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
