"""Taiwan: Taiwan SPCA 台灣防止虐待動物協會, dogs looking for adoption or foster homes."""
import html as H
import json
import re
from scraper.species import pick

NAME = "Taiwan SPCA 台灣防止虐待動物協會"
URL = "https://www.spca.org.tw/help/rehoming"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both


def _field(text, label):
    m = re.search(label + r"\s*[:：]\s*([^\s，,｜|]+)", text)
    return m.group(1) if m else ""


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
    posts = json.loads(m.group(1))["props"]["pageProps"]["posts"][pick("dogs", "cats")]
    recs = []
    for p in posts:
        text = H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p.get("html") or "")))
        sex = _field(text, "性別")
        recs.append({"id": "tw-spca-" + p["slug"], "cc": "TW", "name": p["title"][:60],
                     "breed": _field(text, "品種"), "sex": "公" if sex.startswith("男") else ("母" if sex.startswith("女") else ""),
                     "age": "", "place": _field(text, "所在地"), "org": "Taiwan SPCA", "status": "listed",
                     "photo": p.get("feature_image") or "", "link": "https://www.spca.org.tw/post/" + p["slug"],
                     "note": "徵求認養家庭或中途", "since": (p.get("published_at") or "")[:10]})
    EXTRA["dogs"] = len(recs)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
