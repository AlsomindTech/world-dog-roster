"""Taiwan: 社團法人台灣流浪動物救援協會 (thara.eoffering.org.tw), dog cases.

A case marked for adoption goes to the adoption list; a case still in treatment or looking for sponsors goes to
the help list; cases marked as rehomed, returned or passed away are left out.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean

NAME = "台灣流浪動物救援協會（嘉義、台南）"
URL = "https://thara.eoffering.org.tw/helpproject/helpproject?t_id=1"
COMPLETE = True
MAX_AGE_DAYS = 365  # cases older than a year are not counted as valid
EXTRA = {}
GONE = re.compile(r"已送出|過世|去世|離世|天使|已原放|原放\)|已認養|找到家|已送回|送回\)|已領回|已結案")
ADOPT = re.compile(r"歡迎認養|開放認養|送養|待認養|預約認養|找尋一個家|找家")


def _date(t):
    m = re.search(r"(20\d\d)[/.-](\d{1,2})[/.-](\d{1,2})", t)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"\b(1[01]\d)[-/.](\d{1,2})[-/.](\d{1,2})", t)  # Taiwan year, e.g. 115-01-13
    if m:
        return f"{int(m.group(1)) + 1911}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return ""


def parse(html_text, base):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for card in soup.select("div.card"):
        a = card.select_one("a[href*='helpproject_ct?i_id=']")
        h = card.select_one(".card-title")
        img = card.find("img")
        if not a or not h:  # a dog with no photo is kept (lower tier)
            continue
        m = re.search(r"i_id=(\d+)", a["href"])
        title = clean(h.get_text())
        if not m or GONE.search(title) and not ADOPT.search(title):
            continue
        kind = "adopt" if ADOPT.search(title) else "help"
        name = re.sub(r"^\s*(?:20\d\d[/.-]\d{1,2}[/.-]\d{1,2}|1[01]\d[-/.]\d{1,2}[-/.]\d{1,2})\s*", "", title)
        rec = {"id": "tw-thara-" + m.group(1), "cc": "TW", "name": name[:60], "breed": "", "sex": "", "age": "",
               "place": "嘉義、台南", "org": "台灣流浪動物救援協會", "status": "listed",
               "photo": urljoin(base, img.get("data-original") or img.get("src") or "") if img else "",
               "link": urljoin(base, a["href"]), "note": title[:100], "since": _date(title)}
        if kind == "help":
            rec.update({"status": "help", "list": "help", "note": "救援或醫療中，徵求助養｜" + title[:90]})
        out.append(rec)
    return out


def fetch(f):
    recs, seen = [], set()
    for page in range(1, 40):
        r = f.get(URL if page == 1 else f"{URL}&page={page}", timeout=60)
        r.raise_for_status()
        soup_ok = "helpproject_ct?i_id=" in r.text
        got = [x for x in parse(r.text, r.url) if x["id"] not in seen]
        for x in got:
            seen.add(x["id"])
            recs.append(x)
        if not soup_ok or f"page={page + 1}" not in r.text:
            break
    EXTRA["pages"] = page
    if not recs:
        raise RuntimeError("no cases parsed")
    return recs
