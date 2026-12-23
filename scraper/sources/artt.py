"""Help list, Taiwan: 台灣動物緊急救援小組 (ARTT) open medical cases for injured dogs (cases still taking donations)."""
import re

from bs4 import BeautifulSoup

from scraper.common import clean
from scraper.species import CAT, pick

NAME = "台灣動物緊急救援小組（傷病犬醫療個案）"
URL = "https://www.savedogs.org/index.php/RescueFollowups"
LIST = "help"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    recs = []
    for box in soup.select("div.case-li"):
        a = box.find("a", href=True)
        img = box.find("img")
        if not a:  # a case with no photo is kept (lower tier)
            continue
        m = re.search(r"id=(\d+)", a["href"])
        title = clean(a.get("title") or box.get_text(" "))
        buttons = clean(box.get_text(" "))
        if not m or "已結案" in buttons or ("貓" in title) != CAT and re.search(r"貓|狗|犬", title):
            continue  # closed case, or a cat
        link = "https://www.savedogs.org/index.php/RescueFollowups/page?id=" + m.group(1)
        if not re.search(r"狗|犬|貓", title):
            d = f.get(link, timeout=60)
            body = BeautifulSoup(d.text, "lxml").get_text(" ")
            dogs, cats = len(re.findall(r"狗|犬", body)), len(re.findall(r"貓", body))
            if (cats <= dogs) if CAT else (dogs <= cats):
                continue
        year = re.search(r"\((\d{4})\)", title)
        recs.append({"id": "tw-artt-" + m.group(1), "cc": "TW", "name": re.sub(r"\s*\(\d{4}\)\s*$", "", title)[:60],
                     "breed": "", "sex": "", "age": "", "place": "", "org": "台灣動物緊急救援小組", "status": "help",
                     "photo": img.get("src", "") if img else "", "link": link, "note": "醫療個案，接受捐款",
                     "since": year.group(1) if year else "", "list": "help"})
    EXTRA["cases"] = len(recs)
    return recs
