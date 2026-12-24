"""US: Montgomery County (Maryland) open data 'Adoptable Pets' (updated every two hours)."""
import datetime as dt

from scraper import kinds
from scraper.species import OTHER, pick

NAME = "Montgomery County, MD 政府公開資料 Adoptable Pets"
URL = "https://www.montgomerycountymd.gov/animal-services-adoption-center/"  # the shelter; dogs come from the open data below
DATA_URL = "https://data.montgomerycountymd.gov/d/e54u-qx42"
API = "https://data.montgomerycountymd.gov/resource/e54u-qx42.json?$limit=5000"
SHARED = True  # dogs and cats are on the same pages: read once for both
SEX = {"N": "公（已結紮）", "S": "母（已結紮）", "M": "公", "F": "母"}


def _size(v):
    v = (v or "").upper()
    if v.startswith("X"):
        return "XL"
    for code, words in (("S", ("SMALL", "SML", "TOY")), ("M", ("MED",)), ("L", ("LARGE", "LRG"))):
        if v.startswith(words):
            return code
    return ""


def _age(a):
    a = (a or "").upper().replace("YEARS", "歲").replace("YEAR", "歲").replace("MONTHS", "個月").replace("MONTH", "個月").replace("WEEKS", "週").replace("WEEK", "週")
    return "".join(a.split()) or "未標示"


def fetch(f):
    r = f.get(API)
    r.raise_for_status()
    out = []
    for x in r.json():
        about = (x.get("animaltype") or "").upper()
        if about in ("DOG", "CAT") if OTHER else about != pick("DOG", "CAT"):
            continue
        aid = x.get("animalid", "")
        photo = x.get("url") or ""
        if isinstance(photo, dict):
            photo = photo.get("url", "")
        photo = photo.replace("http://", "https://")
        since = ""
        try:
            since = dt.datetime.fromisoformat(x.get("indate", "")[:19]).date().isoformat()
        except Exception:
            pass
        out.append({
            "id": f"us-moco-{aid}",
            "cc": "US",
            "name": (x.get("petname") or aid).lstrip("*").title(),
            "breed": (x.get("breed") or "").title(),
            "color": (x.get("color") or "").title(),  # as the source writes it
            "size": _size(x.get("petsize")),
            "sex": SEX.get((x.get("sex") or "").upper(), x.get("sex") or "未標示"),
            "age": _age(x.get("petage")),
            "place": "馬里蘭州 Derwood",
            "org": "Montgomery County Animal Services",
            "status": "available",
            "photo": photo,
            "link": f"https://www.petharbor.com/pet.asp?uaid=MONT.{aid}",
            "ref": aid,
            "note": f"編號 {aid}",
            "since": since,
            **({"kind": kinds.kind_of([x.get("breed") or ""], "bird" if about == "BIRD" else "", x.get("breed") or "")} if OTHER else {}),
        })
    return out
