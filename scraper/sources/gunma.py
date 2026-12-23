"""Japan: Gunma Prefecture Animal Protection Centre (群馬県動物愛護センター), dogs looking for new owners.

One list page on the prefecture's site; every dog has its own page with photos.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean
from scraper.species import pick

NAME = "群馬県動物愛護センター（日本 群馬縣）"
URL = pick("https://www.pref.gunma.jp/page/5761.html",
           "https://www.pref.gunma.jp/page/710676.html")
COMPLETE = True
EXTRA = {}
SEX = {"オス": "公", "メス": "母"}


def parse(html_text, base):
    soup = BeautifulSoup(html_text, "lxml")
    m = re.search(r"更新日[：:]\s*(20\d\d)年(\d{1,2})月(\d{1,2})日", soup.get_text(" "))
    EXTRA["page_updated"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""
    out = []
    for h in soup.select("#main_body h4"):
        a = h.find("a", href=True)
        p = h.find_next_sibling("p")
        img = p.find("img") if p else None
        if not a or not re.search(r"/page/\d+\.html$", a["href"]):
            continue
        title = clean(a.get_text(" "))
        nm = re.search(r"ニックネーム[：:]\s*(.+?)(?:ちゃん|くん|君)?（管理番号\s*([\dA-Z-]+)）", title)
        name, ref = (nm.group(1), nm.group(2)) if nm else (title, "")
        parts = [x.strip() for x in clean(p.get_text(" ")).split("、")]
        breed = parts[0] if parts else ""
        age = re.sub(r"才齢?（?推定）?", "歲（推估）", parts[1]) if len(parts) > 1 else ""
        sex = next((SEX[x] for x in parts if x in SEX), "未標示")
        size = next((x for x in parts if re.search(r"型", x)), "")
        neutered = None
        if any(re.search(r"^未(不妊|去勢)", x) for x in parts):
            neutered = False
        elif any(re.search(r"(不妊|去勢)済", x) for x in parts):
            neutered = True
        rec = {"id": "jp-gunma-" + (ref or re.sub(r"\D", "", a["href"])), "cc": "JP", "name": name[:60], "breed": breed,
               "sex": sex, "age": age, "place": "群馬県", "org": "群馬県動物愛護センター", "status": "listed",
               "photo": urljoin(base, img.get("src", "")) if img and img.get("src") else "", "link": urljoin(base, a["href"]), "ref": ref,
               "note": "、".join(parts[3:])[:100], "since": ref[:4] if re.match(r"20\d\d", ref) else ""}
        if len(parts) > 3:
            rec["color"] = parts[3]
        if size:
            rec["size"] = {"小型": "S", "中型": "M", "大型": "L"}.get(size[:2], "")
        if neutered is not None:
            rec["neutered"] = neutered
        out.append(rec)
    return out


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs = parse(r.text, r.url)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
