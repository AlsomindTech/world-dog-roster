"""Japan: Animal Refuge Kansai (ARK, アニマルレフュージ関西), Osaka, Sasayama and Tokyo; dogs for adoption.

The list pages give name, photo and the dog's own page; each dog's page has a table (ARK No., date the dog
came to ARK, place, sex, age, breed), which is read for every dog.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean
from scraper.species import OTHER, pick

NAME = "アニマルレフュージ関西 ARK（日本 大阪、東京）"
URL = pick("https://arkbark.net/adopt/dog/",
           "https://arkbark.net/adopt/cat/",
           "https://arkbark.net/adopt/others/")
COMPLETE = True
EXTRA = {}
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}


def _month(text):
    m = re.search(r"(20\d\d)\s*年\s*(\d{1,2})\s*月", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    m = re.search(r"([A-Za-z]+)\.?,?\s+(20\d\d)", text)
    if m and m.group(1).lower() in MONTHS:
        return f"{m.group(2)}-{MONTHS[m.group(1).lower()]:02d}"
    m = re.search(r"(20\d\d)", text)
    return m.group(1) if m else ""


def parse_list(html_text, base):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for a in soup.select("a.animal-showcase[href]"):
        img, h = a.find("img"), a.select_one(".title")
        if "/pets/" not in a["href"]:  # a dog with no photo is kept (lower tier)
            continue
        photo = urljoin(base, img.get("src", "")) if img and img.get("src") else ""
        up = re.search(r"/uploads/(20\d\d)/(\d\d)/", photo)
        out.append({"link": urljoin(base, a["href"]), "name": clean(h.get_text() if h else (img.get("alt", "") if img else "")),
                    "photo": photo, "uploaded": f"{up.group(1)}-{up.group(2)}" if up else ""})
    return out


def parse_detail(html_text):
    soup = BeautifulSoup(html_text, "lxml")
    facts = {}
    for tr in soup.select(".animal-detail table tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            facts[clean(th.get_text())] = clean(td.get_text(" "))
    return facts


def _pick(facts, rx):
    return next((v for k, v in facts.items() if re.search(rx, k, re.I)), "")


def fetch(f):
    items, seen = [], set()
    for page in range(1, 20):
        r = f.get(URL if page == 1 else f"{URL}page/{page}/", timeout=60)
        if r.status_code == 404:
            break
        r.raise_for_status()
        got = [x for x in parse_list(r.text, r.url) if x["link"] not in seen]
        if not got:
            break
        for x in got:
            seen.add(x["link"])
            items.append(x)
        if pick("/adopt/dog/page/", "/adopt/cat/page/", "/adopt/others/page/") + f"{page + 1}/" not in r.text:
            break
    EXTRA["pages"] = page
    recs = []
    for x in items:
        facts = {}
        try:
            d = f.get(x["link"], timeout=60)
            if d.status_code == 200:
                facts = parse_detail(d.text)
        except Exception:
            pass
        sex = _pick(facts, r"性別|^sex")
        ref = _pick(facts, r"ARK\s*No")
        came = _month(_pick(facts, r"来た|入所|保護|arrived"))
        rec = {"id": "jp-ark-" + (re.sub(r"[^A-Za-z0-9-]", "", ref) or re.sub(r"\W", "", x["link"].rstrip("/").rsplit("/", 1)[-1])[:40]),
               "cc": "JP", "name": x["name"][:60], "breed": _pick(facts, r"犬種|猫種|動物種|種類|breed"),
               "sex": "公" if re.search(r"オス|男の子|^male", sex, re.I) else "母" if re.search(r"メス|女の子|female", sex, re.I) else "未標示",
               "age": _pick(facts, r"年齢|^age")[:40], "place": _pick(facts, r"場所|ロケーション|location")[:40] or "大阪",
               "org": "アニマルレフュージ関西 ARK", "status": "listed", "photo": x["photo"], "link": x["link"],
               "ref": ref, "note": _pick(facts, r"経緯|理由|background")[:100], "since": came or x["uploaded"]}
        recs.append(rec)
    EXTRA["with_details"] = sum(1 for r in recs if r["ref"])
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
