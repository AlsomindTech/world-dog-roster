"""Europe: TailHarbor, an index of about 2,900 shelters in about 40 European countries.

Read from its public 'dogs for adoption in <country>' pages (allowed in robots.txt), 24 dogs per page.
Each page carries the dogs' data (name, breed, sex, age, shelter, city, photo, available or reserved),
so only dogs are read, and the page count per country comes from the site's own total.
"""
import json
import re

from scraper.common import clean

NAME = "TailHarbor（歐洲約 40 國、近 3,000 家收容所彙整）"
URL = "https://tailharbor.eu/"
COMPLETE = False  # judged per country, see COMPLETE_SCOPES
COMPLETE_SCOPES = set()
EXTRA = {}
PER_PAGE = 24
# Since 2026-11 the country pages show one page only (?page=N returns the same dogs), the full search
# (/animals?...) is closed to crawlers in robots.txt, and the site carries a scraper trap. So only the first
# page of each country is read: about 24 dogs per country, with full details.
MAX_PAGES_PER_COUNTRY = 1

COUNTRY_SLUG = {
    "DE": "germany", "FR": "france", "PL": "poland", "ES": "spain", "GB": "united-kingdom", "UA": "ukraine",
    "IT": "italy", "NL": "netherlands", "PT": "portugal", "CZ": "czech-republic", "HU": "hungary", "GR": "greece",
    "CH": "switzerland", "RO": "romania", "BE": "belgium", "BY": "belarus", "AT": "austria", "SK": "slovakia",
    "SE": "sweden", "BA": "bosnia-and-herzegovina", "EE": "estonia", "LT": "lithuania", "BG": "bulgaria",
    "HR": "croatia", "CY": "cyprus", "IE": "ireland", "SI": "slovenia", "RS": "serbia", "LV": "latvia",
    "FI": "finland", "DK": "denmark", "TR": "turkey", "NO": "norway", "MK": "north-macedonia", "AL": "albania",
    "ME": "montenegro", "LU": "luxembourg", "MT": "malta", "XK": "kosovo",
}
SEX = {"MALE": "公", "FEMALE": "母"}
SIZE = {"SMALL": "小型", "MEDIUM": "中型", "LARGE": "大型", "EXTRA_LARGE": "特大型", "XLARGE": "特大型"}
SIZE_CODE = {"SMALL": "S", "MEDIUM": "M", "LARGE": "L", "EXTRA_LARGE": "XL", "XLARGE": "XL"}
AGE_GROUP = {"BABY": "幼犬", "PUPPY": "幼犬", "YOUNG": "青年犬", "ADULT": "成犬", "SENIOR": "老犬"}
PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')


def parse_page(html_text):
    """Return (animals, total) from one country page."""
    try:
        txt = "".join(json.loads('"' + c + '"') for c in PUSH_RE.findall(html_text))
    except Exception:
        txt = ""
    i = txt.find('"initialAnimals":')
    if i < 0:
        return [], None
    dec = json.JSONDecoder()
    animals, end = dec.raw_decode(txt, i + len('"initialAnimals":'))
    m = re.match(r'\s*,\s*"totalCount"\s*:\s*(\d+)', txt[end:end + 60])
    total = int(m.group(1)) if m else None
    return animals, total


def to_record(a, page_cc):
    photo = a.get("photo") or {}
    stored = (photo.get("storedUrl") or "").strip()
    if not stored or (a.get("animalType") or "DOG") != "DOG":
        return None
    shelter = a.get("shelter") or {}
    country = (shelter.get("country") or {}).get("code") or page_cc
    breeds = a.get("breeds") or []
    primary = next((b.get("name") for b in breeds if b.get("isPrimary")), breeds[0].get("name") if breeds else "")
    breed = "混種" if (primary or "").lower().startswith("mixed breed") else (primary or "")
    y, mo = a.get("ageYears"), a.get("ageMonths")
    age = (f"{y}歲" if y else "") + (f"{mo}個月" if mo else "")
    if not age:
        age = AGE_GROUP.get(a.get("ageGroup") or "", "")  # the site's age group when it gives no age
    status = {"AVAILABLE": "available", "RESERVED": "reserved"}.get(a.get("status"), "listed")
    if a.get("adoptionConfirmed"):
        status = "adopted"
    return {
        "id": f"th-{a.get('id')}", "cc": "GB" if country == "UK" else country,
        "name": clean(a.get("name")) or "未命名", "breed": breed, "sex": SEX.get(a.get("gender"), "未標示"),
        "age": age, "color": clean(a.get("color")), "size": SIZE_CODE.get(a.get("size") or "", ""),
        "place": clean(shelter.get("city")), "org": clean(shelter.get("name")), "status": status,
        "photo": stored, "thumb": (photo.get("thumbnailUrl") or "").strip(),
        "link": f"https://tailharbor.eu/animals/{a.get('slug')}", "note": SIZE.get(a.get("size") or "", ""),
        "since": (a.get("firstSeenAt") or "")[:10], "scope": page_cc,
    }


def fetch(f):
    COMPLETE_SCOPES.clear()
    EXTRA.clear()
    recs, seen, per_country, failed = [], set(), {}, []
    for cc, slug in COUNTRY_SLUG.items():
        base = f"https://tailharbor.eu/adopt/{slug}/dogs"
        total, got, page, bad = None, 0, 1, 0
        try:
            while page <= MAX_PAGES_PER_COUNTRY:
                r = f.get(base if page == 1 else f"{base}?page={page}", timeout=90)
                if r.status_code == 404:
                    break
                if r.status_code >= 500 and total:  # one bad page: note it and go on with the next page
                    bad += 1
                    failed.append(f"{cc}: HTTP {r.status_code} at page {page}")
                    if bad >= 5:
                        break
                    page += 1
                    continue
                r.raise_for_status()
                animals, t = parse_page(r.text)
                if total is None:
                    total = t or 0
                if not animals:
                    break
                for a in animals:
                    rec = to_record(a, cc)
                    if rec and rec["id"] not in seen:
                        seen.add(rec["id"])
                        recs.append(rec)
                        got += 1
                if page * PER_PAGE >= (total or 0):
                    break
                page += 1
        except Exception as e:
            failed.append(f"{cc}: {type(e).__name__} at page {page}")
        per_country[cc] = [got, total]
        print(f"  tailharbor {cc}: {got} of {total} dogs" + (f", problems: {[x for x in failed if x.startswith(cc + ':')][:3]}" if bad or any(x.startswith(cc + ':') for x in failed) else ""), flush=True)
        if total is not None and got >= 0.97 * total and not any(x.startswith(cc + ":") for x in failed):
            COMPLETE_SCOPES.add(cc)
    EXTRA["per_country_got_vs_site_total"] = per_country
    EXTRA["failed"] = failed
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
