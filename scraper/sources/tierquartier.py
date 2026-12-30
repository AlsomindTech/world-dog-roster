"""Austria: TierQuarTier Wien, the City of Vienna's own animal home: dogs, cats and small animals looking for a home.

The page asks the site for its list (a request with the settings that stand in the page) and gets every animal's name, number, breed, age,
sex and photo, with the address of the animal's own page.
"""
import html
import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean, img_url
from scraper.species import OTHER, pick
from scraper.words import not_offered

NAME = "TierQuarTier Wien（奧地利 維也納市）"
URL = "https://www.tierquartier.at/" + pick("hunde/", "katzen/", "kleintiere/")
COMPLETE = True
EXTRA = {}


def photo(value, base):
    """The address of the picture in a piece of the page: an <img>, a picture set as a background, or the first address of a picture."""
    soup = BeautifulSoup(str(value or ""), "lxml")
    img = soup.find("img")
    if img is not None and img_url(img, base):
        return img_url(img, base)
    m = re.search(r"(?:https?:)?//[^\s\"'()<>\\]+?\.(?:jpe?g|png|webp)|/wp-content/[^\s\"'()<>\\]+?\.(?:jpe?g|png|webp)", html.unescape(str(value or "")).replace("\\/", "/"), re.I)
    return urljoin(base, m.group(0)) if m else ""


def text(value):
    return clean(BeautifulSoup(str(value or ""), "lxml").get_text(" "))


def parse(rows, base):
    out, EXTRA["taken"] = [], 0
    for x in rows:
        name, number = text(x.get("title")), str(x.get("tq_ID") or "")
        said = [text(x.get(k)) for k in ("special_div", "custom_desc", "is_new")]
        if not name or not x.get("permalink"):
            continue
        if not_offered(name) or any(not_offered("", s) for s in said if s):
            EXTRA["taken"] += 1
            continue
        gender, fixed = text(x.get("gender_name")).lower(), text(x.get("neutered_desc")).lower()
        sex = "公" if gender.startswith("männlich") else "母" if gender.startswith("weiblich") else "未標示"
        if sex != "未標示" and fixed.startswith("kastriert"):
            sex += "（已結紮）"
        breed = text(x.get("breed_crossbreed"))
        breed = re.sub(r"\s*\((?:Mischling|Mix)\)", "-Mischling", breed).strip("- ") if breed.lower() != "(mischling)" else "Mischling"
        rec = {"id": "at-tierquartier-" + (number or str(x["ID"])), "cc": "AT", "name": name[:40], "breed": breed[:60], "sex": sex, "age": text(x.get("age_desc")), "place": "Wien",
               "org": "TierQuarTier Wien (Stadt Wien)", "status": "listed", "photo": photo(x.get("img"), base), "link": x["permalink"], "ref": number, "note": "", "since": ""}
        if OTHER:
            rec["kind"] = kinds.kind_of([breed, name])
        out.append(rec)
    return out


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    box = BeautifulSoup(r.text, "lxml").select_one("textarea.settings")
    settings = json.loads(html.unescape(box.get_text())) if box is not None else {}
    if not settings.get("search_url"):
        raise RuntimeError(pick("no dogs parsed", "no cats parsed", "no animals parsed"))
    column = {"data": "ID", "name": "", "searchable": True, "orderable": True, "search": {"value": "", "regex": False}}
    g = f.post("https://www.tierquartier.at/wp-json/" + settings["search_url"], json={
        "draw": 1, "columns": [column], "order": [], "start": 0, "length": -1, "search": {"value": "", "regex": False, "attrs": settings}})
    g.raise_for_status()
    answer = g.json()
    rows, said = answer.get("data") or [], int(answer.get("recordsTotal") or 0)
    recs = parse(rows, r.url)
    EXTRA.update(said=said, read=len(rows))
    if len(rows) < said:
        raise RuntimeError(f"{len(rows)} of {said} animals read")
    if not recs and not OTHER:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
