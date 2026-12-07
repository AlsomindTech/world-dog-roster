"""Taiwan: 台灣認養地圖 (meetpets.org.tw), people and groups posting dogs for adoption."""
import re

from bs4 import BeautifulSoup

from scraper.common import clean

NAME = "台灣認養地圖（民間送養刊登）"
URL = "https://www.meetpets.org.tw/pets/dog"
COMPLETE = True
MAX_AGE_DAYS = 180  # posts older than this are not counted as valid
FEED = "https://www.meetpets.org.tw/pets/dog/feed"
EXTRA = {}
DONE = re.compile(r"已送出|找到家了|已認養|已被認養|送出了")


def parse(html_text):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for item in soup.select("div.view-item-pets-dog"):
        a = item.select_one(".view-data-node-title a")
        img = item.find("img")
        if not a:  # a dog with no photo is kept (lower tier)
            continue
        node = re.search(r"/content/(\d+)", a["href"])
        if not node:
            continue
        title = clean(a.get_text())
        thumb = img.get("src", "") if img else ""
        photo = thumb.replace("/imagecache/pet_promo_100x75/", "/imagecache/normal/")
        field = lambda cls: clean((item.select_one(cls) or BeautifulSoup("", "lxml")).get_text())
        name = field(".view-data-node-data-field-pet-name-field-pet-name-value") or title
        out.append({"id": f"tw-meetpets-{node.group(1)}", "cc": "TW", "name": name[:60], "breed": "", "sex": "",
                    "age": field(".view-data-node-data-field-pet-age-field-pet-age-value").replace(" 了", ""),
                    "place": field(".view-data-node-data-field-county-field-county-value"),
                    "org": "台灣認養地圖",
                    "status": "adopted" if DONE.search(title) else "listed",
                    "photo": photo, "link": "https://www.meetpets.org.tw/content/" + node.group(1),
                    "note": title[:80]})
    return out


def post_dates(f):
    """Post numbers grow over time; the feed gives the date of the newest posts. A post is at least as new as the
    newest feed post with a smaller or equal number. Older posts get no date (and are left out as too old)."""
    r = f.get(FEED, timeout=60)
    r.raise_for_status()
    import email.utils
    marks = []
    for node, when in re.findall(r"<item>.*?<link>[^<]*/content/(\d+)</link>.*?<pubDate>(.*?)</pubDate>", r.text, re.S):
        try:
            marks.append((int(node), email.utils.parsedate_to_datetime(when).date().isoformat()))
        except Exception:
            pass
    return sorted(marks)


def fetch(f):
    recs, seen = [], set()
    marks = post_dates(f)
    for page in range(0, 30):
        r = f.get(URL if page == 0 else f"{URL}?page={page}", timeout=60)
        r.raise_for_status()
        got = [x for x in parse(r.text) if x["id"] not in seen]
        if not got:
            break
        for x in got:
            seen.add(x["id"])
            recs.append(x)
    for x in recs:
        n = int(x["id"].rsplit("-", 1)[-1])
        lower = [d for node, d in marks if node <= n]
        x["since"] = lower[-1] if lower else ""
    EXTRA["pages"] = page
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
