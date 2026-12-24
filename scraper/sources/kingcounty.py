"""US: King County (Washington) open data 'Lost, found, adoptable pets' (Regional Animal Services of King County);
only records of type ADOPTABLE whose animal type is Dog.

Each dog's own page is its PetHarbor page (the shelter's adoption system), built from the animal id the same way
as Montgomery County. Street addresses in the data (where a lost or found animal was seen) are not read.
"""
import datetime as dt

from scraper import kinds
from scraper.species import OTHER, pick

NAME = "King County, WA 政府公開資料 Lost, found, adoptable pets（只取可認養的" + pick("狗", "貓", "其他動物") + "）"
URL = "https://kingcounty.gov/en/dept/executive-services/animals-pets-pests/regional-animal-services"
DATA_URL = "https://data.kingcounty.gov/d/yaai-7frk"
API = "https://data.kingcounty.gov/resource/yaai-7frk.json?$limit=5000&record_type=ADOPTABLE"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both


def _sex(g):
    g = (g or "").lower()
    base = "母" if "female" in g else "公" if "male" in g else "未標示"
    if base != "未標示" and ("spayed" in g or "neutered" in g):
        base += "（已結紮）"
    return base


def _age(a):
    a = (a or "").upper().replace("YEARS", "歲").replace("YEAR", "歲").replace("MONTHS", "個月").replace("MONTH", "個月")
    a = a.replace("WEEKS", "週").replace("WEEK", "週")
    return "".join(a.split())


def fetch(f):
    r = f.get(API)
    r.raise_for_status()
    out = []
    for x in r.json():
        about = (x.get("animal_type") or "").strip().lower()
        if (x.get("record_type") or "").upper() != "ADOPTABLE" or (about in ("dog", "cat", "barn cat", "") if OTHER
                                                                   else about not in pick(("dog",), ("cat", "barn cat"))):
            continue
        aid = (x.get("animal_id") or "").strip()
        if not aid:
            continue
        img = x.get("image") or {}
        photo = (img.get("url") if isinstance(img, dict) else img) or ""
        since = ""
        try:
            since = dt.datetime.fromisoformat((x.get("date") or "")[:19]).date().isoformat()
        except Exception:
            pass
        out.append({
            "id": f"us-kingco-{aid}",
            "cc": "US",
            "name": (x.get("animal_name") or aid).strip().title()[:60],
            "breed": (x.get("animal_breed") or "").strip().title(),
            "color": (x.get("animal_color") or "").strip().title(),
            "sex": _sex(x.get("animal_gender")),
            "age": _age(x.get("age")),
            "place": "King County, Washington",
            "org": "Regional Animal Services of King County",
            "status": "available",
            "photo": photo.replace("http://", "https://"),
            "link": f"https://www.petharbor.com/pet.asp?uaid=KING.{aid}",
            "ref": aid,
            "note": f"編號 {aid}",
            "since": since,
            **({"kind": kinds.kind_of([x.get("animal_breed") or "", about])} if OTHER else {}),
        })
    if not out and not OTHER:
        raise RuntimeError("no adoptable dogs in the open data")
    return out
