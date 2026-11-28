"""United States (plus a few other countries): Rescue Me! dog listings, one page per state.

robots.txt on dog.rescueme.org allows all crawlers except one named bot.
Each state page lists every current dog post with name, sex, breed, place and photo.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import clean

NAME = "Rescue Me!（美國各州，個人與救援團體刊登）"
URL = "https://dog.rescueme.org/"
COMPLETE = True
EXTRA = {}

STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
    "DistrictofColumbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas",
    "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi",
    "Missouri", "Montana", "Nebraska", "Nevada", "NewHampshire", "NewJersey", "NewMexico", "NewYork",
    "NorthCarolina", "NorthDakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "RhodeIsland",
    "SouthCarolina", "SouthDakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "WestVirginia", "Wisconsin", "Wyoming", "PuertoRico",
]
OTHER = {"Canada": "CA", "UnitedKingdom": "GB", "Mexico": "MX", "Australia": "AU", "Ireland": "IE"}


def parse(html_text, cc):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for card in soup.select("div.card._cl"):
        rid = card.select_one("._rid")
        link = card.select_one("a._cdlk")
        img = card.select_one("img._pp")
        if not rid or not link:
            continue
        pid = clean(rid.get_text())
        photo = (img.get("data-original") or img.get("src") or "").strip() if img else ""
        if "loader" in photo or "loading" in photo:
            photo = ""
        name = clean(card.select_one("._cpn").get_text()) if card.select_one("._cpn") else ""
        sx = card.select_one("._csxd")
        sxt = clean(sx.get_text()).lower() if sx else ""
        sex = "母" if "female" in sxt else ("公" if "male" in sxt else "未標示")
        breed_el = card.select_one("._ctm")
        place_el = card.select_one("._clom")
        classes = card.get("class", [])
        since = ""
        m = re.match(r"(\d\d)-(\d\d)-(\d\d)-", pid)
        if m:
            since = f"20{m.group(1)}-{m.group(2)}-{m.group(3)}"
        out.append({
            "id": f"rescueme-{pid}", "cc": cc, "name": name or "未命名",
            "breed": clean(breed_el.get_text(" ")) if breed_el else "", "sex": sex, "age": "",
            "place": clean(place_el.get_text(" ")) if place_el else "", "org": "Rescue Me!（刊登者自行聯絡）",
            "status": "listed", "photo": photo, "link": link.get("href", "").strip(),
            "note": "緊急：可能很快被安樂死" if "_fu" in classes else "", "since": since,
        })
    return out


def fetch(f):
    global COMPLETE
    COMPLETE = True
    EXTRA.clear()
    recs, seen, failed, missing = [], set(), [], []
    pages = [(s, "US") for s in STATES] + list(OTHER.items())
    for slug, cc in pages:
        try:
            r = f.get(f"{URL}{slug}", timeout=90)
            if r.status_code == 404:
                missing.append(slug)
                continue
            r.raise_for_status()
            for x in parse(r.text, cc):
                if x["id"] not in seen:
                    seen.add(x["id"])
                    recs.append(x)
        except Exception as e:
            failed.append(f"{slug}: {type(e).__name__}")
    EXTRA["failed"] = failed
    EXTRA["missing"] = missing
    if failed:
        COMPLETE = False
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
