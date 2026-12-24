"""United States (plus a few other countries): Rescue Me! dog listings, one page per state. Cats have their own address, and
in the run for other animals rabbits, birds, horses, farm animals, small mammals and reptiles have theirs (its lists of wild
animals and wild birds are not read).

robots.txt on dog.rescueme.org allows all crawlers except one named bot.
Each state page lists every current dog post with name, sex, breed, place and photo.
"""
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.species import OTHER, pick

NAME = "Rescue Me!（美國各州，個人與救援團體刊登）"
URL = pick("https://dog.rescueme.org/",
           "https://cat.rescueme.org/",
           "https://rabbit.rescueme.org/")
LISTS = pick(((URL, ""),), ((URL, ""),),
             ((URL, "rabbit"), ("https://bird.rescueme.org/", "bird"), ("https://horse.rescueme.org/", "horse"), ("https://farmanimal.rescueme.org/", ""),
              ("https://rodent.rescueme.org/", "small"), ("https://reptile.rescueme.org/", "reptile")))
MAX_AGE_DAYS = 180  # posts older than this are not counted as valid
COMPLETE = True
EXTRA = {}
COMPLETE_SCOPES = set()
PAGE_CAP = 250  # a state page shows at most this many posts

STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
    "DistrictofColumbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas",
    "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi",
    "Missouri", "Montana", "Nebraska", "Nevada", "NewHampshire", "NewJersey", "NewMexico", "NewYork",
    "NorthCarolina", "NorthDakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "RhodeIsland",
    "SouthCarolina", "SouthDakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "WestVirginia", "Wisconsin", "Wyoming", "PuertoRico",
]
ABROAD = {"Canada": "CA", "UnitedKingdom": "GB", "Mexico": "MX", "Australia": "AU", "Ireland": "IE"}


# posters often write in the name that the animal has found a home or is promised to someone
TAKEN = re.compile(r"\badopted\b|\badopt(?:ion)?\s*pend|\bpending\b|\bon\s+hold\b|\breserved\b", re.I)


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
            "place": clean(place_el.get_text(" ")) if place_el else "", "org": "Rescue Me!",
            "status": "reserved" if TAKEN.search(name) else "listed", "photo": photo, "link": link.get("href", "").strip(),
            "note": "緊急：可能很快被安樂死" if "_fu" in classes else "", "since": since,
        })
    return out


def fetch(f):
    global COMPLETE
    COMPLETE = False  # big states show only their newest posts, so 'left' is judged per state
    EXTRA.clear()
    COMPLETE_SCOPES.clear()
    recs, seen, failed, missing, capped = [], set(), [], [], []
    pages = [(url, about, s, cc) for url, about in LISTS for s, cc in [(s, "US") for s in STATES] + list(ABROAD.items())]
    for url, about, slug, cc in pages:
        try:
            r = f.get(f"{url}{slug}", timeout=90)
            if r.status_code == 404:
                missing.append(slug)
                continue
            r.raise_for_status()
            got = parse(r.text, cc)
            if OTHER:
                slug = urlparse(url).hostname.split(".")[0] + "/" + slug
                for x in got:  # the breed only says "Pet Bird" or "Small Mammal"; the name often says which
                    x["kind"] = kinds.kind_of([x["name"], x["breed"]], about)
                    if x["breed"] in ("Pet Bird", "Farm Animal", "Small Mammal", "Reptile/Amphibian"):
                        x["breed"] = ""
            if len(got) >= PAGE_CAP:
                capped.append(slug)
            else:
                COMPLETE_SCOPES.add(slug)
            for x in got:
                x["scope"] = slug
                if x["id"] not in seen:
                    seen.add(x["id"])
                    recs.append(x)
        except Exception as e:
            failed.append(f"{slug}: {type(e).__name__}")
    EXTRA["failed"] = failed
    EXTRA["missing"] = missing
    EXTRA["capped_at_250"] = capped
    if not recs:
        raise RuntimeError("no animals parsed")
    return recs
