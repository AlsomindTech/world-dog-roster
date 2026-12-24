"""South Korea: KARA (동물권행동 카라), animals available for adoption; dogs only.

The list says for each animal: species (개 = dog), sex, neutered or not, birth year, weight, colour.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.species import OTHER, pick

NAME = "동물권행동 카라 KARA（韓國 首爾）"
URL = "https://ekara.org/kams/adopt?status=%EC%9E%85%EC%96%91%EA%B0%80%EB%8A%A5"  # status = 입양가능 (can be adopted)
COMPLETE = True
OWN_PAGES = False  # an animal's own page also tells what became of the other animals of the same rescue; the list holds only 입양가능
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both


def parse(html_text, base):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for card in soup.select("div.card"):
        a = card.select_one("h2 a[href*='/kams/adopt/']") or card.select_one("a[href*='/kams/adopt/']")
        img = card.find("img")
        info = card.select_one("p.text-secondary")
        if not a or not info:  # a dog with no photo is kept (lower tier)
            continue
        m = re.search(r"/kams/adopt/(\d+)", a["href"])
        lines = [clean(x) for x in info.stripped_strings]
        if not m or not lines or (lines[0] in ("개", "고양이") if OTHER else lines[0] != pick("개", "고양이")):
            continue  # only this run's animals
        sexline = lines[1] if len(lines) > 1 else ""
        rest = [x.strip() for x in (lines[2] if len(lines) > 2 else "").split("/")]
        born = re.search(r"(20\d\d)년생", rest[0]) if rest else None
        rec = {"id": "kr-kara-" + m.group(1), "cc": "KR", "name": clean(a.get_text())[:60], "breed": "",
               "sex": "母" if "암컷" in sexline else "公" if "수컷" in sexline else "未標示",
               "age": f"{born.group(1)}年生（推估）" if born else "", "place": "서울", "org": "동물권행동 카라 KARA",
               "status": "listed", "photo": urljoin(base, img.get("src", "")) if img and img.get("src") else "", "link": urljoin(base, a["href"]),
               "note": " / ".join(rest)[:100]}
        if "중성화 O" in sexline:
            rec["neutered"] = True
        elif "중성화 X" in sexline:
            rec["neutered"] = False
        if len(rest) > 2 and rest[2]:
            rec["color"] = rest[2]
        if re.search(r"\d+\s*마리", rec["name"]) and re.search(r"구조|입양\s*\d", rec["name"]):
            rec["tier"] = 3  # an appeal for a whole group ("15 dogs rescued from ..."), not one animal
        if OTHER:
            rec["kind"] = kinds.kind_of([lines[0], rec["name"]])
        out.append(rec)
    return out


def fetch(f):
    recs, seen = [], set()
    for page in range(1, 40):
        r = f.get(URL if page == 1 else f"{URL}&page={page}", timeout=60)
        r.raise_for_status()
        cards = r.text.count("/kams/adopt/")
        got = [x for x in parse(r.text, r.url) if x["id"] not in seen]
        for x in got:
            seen.add(x["id"])
            recs.append(x)
        if not cards or f"page={page + 1}&" not in r.text:
            break
    EXTRA["pages"] = page
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
