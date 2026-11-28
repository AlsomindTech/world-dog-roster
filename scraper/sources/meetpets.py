"""Taiwan: 台灣認養地圖 (meetpets.org.tw), people and groups posting dogs for adoption."""
import re

from bs4 import BeautifulSoup

from scraper.common import clean

NAME = "台灣認養地圖（民間送養刊登）"
URL = "https://www.meetpets.org.tw/pets/dog"
COMPLETE = True
EXTRA = {}
DONE = re.compile(r"已送出|找到家了|已認養|已被認養|送出了")


def parse(html_text):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for item in soup.select("div.view-item-pets-dog"):
        a = item.select_one(".view-data-node-title a")
        img = item.find("img")
        if not a or not img:
            continue
        node = re.search(r"/content/(\d+)", a["href"])
        if not node:
            continue
        title = clean(a.get_text())
        thumb = img.get("src", "")
        photo = thumb.replace("/imagecache/pet_promo_100x75/", "/imagecache/normal/")
        field = lambda cls: clean((item.select_one(cls) or BeautifulSoup("", "lxml")).get_text())
        name = field(".view-data-node-data-field-pet-name-field-pet-name-value") or title
        out.append({"id": f"tw-meetpets-{node.group(1)}", "cc": "TW", "name": name[:60], "breed": "", "sex": "",
                    "age": field(".view-data-node-data-field-pet-age-field-pet-age-value").replace(" 了", ""),
                    "place": field(".view-data-node-data-field-county-field-county-value"),
                    "org": "台灣認養地圖（個人或團體刊登）",
                    "status": "adopted" if DONE.search(title) else "listed",
                    "photo": photo, "link": "https://www.meetpets.org.tw/content/" + node.group(1),
                    "note": title[:80]})
    return out


def fetch(f):
    recs, seen = [], set()
    for page in range(0, 30):
        r = f.get(URL if page == 0 else f"{URL}?page={page}", timeout=60)
        r.raise_for_status()
        got = [x for x in parse(r.text) if x["id"] not in seen]
        if not got:
            break
        for x in got:
            seen.add(x["id"])
            recs.append(x)
    EXTRA["pages"] = page
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
