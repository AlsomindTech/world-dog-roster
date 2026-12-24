"""Japan: TSUBASA (認定NPO法人TSUBASA, Saitama), a rescue group for pet birds; birds looking for a new home.

Three list pages (small, medium, large birds). Each entry has the bird's own page, a photo and a table (name, species, sex,
birth date, day it came in). Entries that say requests are stopped, because talks with a new owner go on, are left out.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean, img_url
from scraper.words import not_offered

NAME = "認定NPO法人 TSUBASA（日本 埼玉縣，鳥類救援）"
URL = "https://www.tsubasa.ne.jp/foster-bird/mtb-entry/small/"
LISTS = ("small", "medium", "big")
COMPLETE = True
EXTRA = {}
ROW = re.compile(r"\s+")


def table(article):
    """{label without spaces: value} of the entry's table."""
    out = {}
    for tr in article.find_all("tr"):
        cells = [clean(td.get_text(" ")) for td in tr.find_all(["td", "th"])]
        if len(cells) >= 2 and cells[0]:
            out.setdefault(ROW.sub("", cells[0]), cells[1])
    return out


def parse(html_text, base):
    out, stopped = [], 0
    for art in BeautifulSoup(html_text, "lxml").select("div.j-blogarticle"):
        head = art.select_one("a.j-blog-header[href]")
        if head is None:
            continue
        title = clean(head.get_text(" "))
        t = table(art)
        species = t.get("種類") or (re.split("[＠@]", title)[1] if re.search("[＠@]", title) else "")
        if not species and not kinds.find(title, "bird"):
            continue  # a notice, not a bird
        text = clean(art.get_text(" "))
        if not_offered(title, text):
            stopped += 1
            continue
        name = re.sub(r"\s*\d{4}年.*$", "", re.split("[＠@]", title)[0]).strip()
        sex = t.get("性別", "")
        came = re.search(r"(20\d\d)年\s*(\d{1,2})月(?:\s*(\d{1,2})日)?", t.get("引き取り日", ""))
        img = art.find("img")
        link = urljoin(base, head["href"])
        out.append({"id": "jp-tsubasa-" + re.sub(r"[^0-9A-Za-z]+", "-", link.rstrip("/").rsplit("/", 1)[-1]).strip("-"),
                    "cc": "JP", "name": name[:60] or species, "breed": species[:40],
                    "sex": "公" if sex.startswith("オス") else "母" if sex.startswith("メス") else "未標示",
                    "age": (t.get("生年月日", "") if "不明" not in t.get("生年月日", "") else "")[:40], "place": "埼玉県 羽生市",
                    "org": "認定NPO法人 TSUBASA", "status": "listed", "photo": img_url(img, base) if img is not None else "",
                    "link": link, "note": "｜".join(x for x in (species, t.get("その他", ""), t.get("治療歴", "")) if x)[:100],
                    "since": "-".join([came.group(1)] + [f"{int(x):02d}" for x in came.groups()[1:] if x]) if came else "",
                    "kind": kinds.kind_of([species, title], "bird")})
    return out, stopped


def fetch(f):
    recs, stopped = [], 0
    for size in LISTS:
        r = f.get(f"https://www.tsubasa.ne.jp/foster-bird/mtb-entry/{size}/", timeout=60)
        r.raise_for_status()
        part, no = parse(r.text, r.url)
        EXTRA[size] = len(part)
        stopped += no
        recs += part
    EXTRA["requests_stopped"] = stopped
    if not recs:
        raise RuntimeError("no birds parsed")
    return recs
