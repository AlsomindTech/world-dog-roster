"""Taiwan: 中華民國流浪動物花園協會 (doghome.org.tw), dogs waiting for adoption. The page lists cats and dogs; dogs are picked from each profile page."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean
from scraper.species import CAT, pick

NAME = "中華民國流浪動物花園協會"
URL = "https://www.doghome.org.tw/all_stories.php"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both


def _text(r):
    return r.content.decode("big5", "replace") if b"charset=big5" in r.content[:3000].lower() or not r.encoding or r.encoding.lower() in ("iso-8859-1", "big5") else r.text


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(_text(r), "lxml")
    cards = {}
    for a in soup.select("a[href*='my_story.php?ID=']"):
        m = re.search(r"ID=(\d+)", a["href"])
        img = a.find("img")
        if m and img:
            cards[m.group(1)] = (clean(img.get("title") or img.get("alt") or ""), urljoin(r.url, img["src"]),
                                 urljoin(r.url, a["href"]))
    recs, cats = [], 0
    for pid, (name, photo, link) in cards.items():
        d = f.get(link, timeout=60)
        body = BeautifulSoup(_text(d), "lxml").get_text(" ")
        dog = len(re.findall(r"犬|狗|汪", body + name))
        cat = len(re.findall(r"貓|喵", body + name))
        if (dog >= cat) if CAT else (cat >= dog):
            cats += 1
            continue
        q = re.search(r'["“”]([^"“”]+)["“”]', name)
        short = q.group(1) if q else re.split(r"[∼~]", name)[-1]
        recs.append({"id": "tw-doghome-" + pid, "cc": "TW", "name": clean(short)[:60] or name,
                     "breed": "", "sex": "", "age": "", "place": "台北", "org": "中華民國流浪動物花園協會",
                     "status": "listed", "photo": photo, "link": link, "note": name[:80]})
    EXTRA.update({"dogs": len(recs), "others_skipped" if CAT else "cats_skipped": cats})
    if not cards:
        raise RuntimeError("no animals parsed")
    return recs
