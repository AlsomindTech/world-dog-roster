"""Help list: CUDDLY fundraisers for sick or injured dogs, run by vetted shelters and rescues (mostly USA)."""
from scraper.countries import NAME_TO_CC
from scraper.species import SPECIES

NAME = "CUDDLY（收容所為傷病狗募醫療費）"
URL = "https://cuddly.com/campaigns"
LIST = "help"
COMPLETE = True
MAX_AGE_DAYS = 180
EXTRA = {}
API = "https://v2-api.prod2.cuddlytechnology.com/api/v1/campaigns"
US_STATES = {s.lower() for s in (
    "Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois "
    "Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota Mississippi Missouri "
    "Montana Nebraska Nevada Ohio Oklahoma Oregon Pennsylvania Tennessee Texas Utah Vermont Virginia Washington "
    "Wisconsin Wyoming").split()} | {"new hampshire", "new jersey", "new mexico", "new york", "north carolina",
                                     "north dakota", "rhode island", "south carolina", "south dakota", "west virginia",
                                     "district of columbia", "puerto rico"}
MAX_PAGES = 150


def to_record(c):
    if c.get("species") != SPECIES or c.get("status") != "active" or not c.get("profile_photo"):
        return None
    if c.get("has_graphic_profile_photo"):
        return None  # keep injury photos off the page
    state = (c.get("state_code") or "").strip()
    cc = "US" if state.lower() in US_STATES else NAME_TO_CC.get(state.lower(), "XX")
    goal = (c.get("goal_amount_cents") or 0) / 100
    got = (c.get("funded_amount_cents") or 0) / 100
    need = {"goal": round(goal), "raised": round(got), "cur": "USD"} if goal else ""
    org = (c.get("organization") or {}).get("name", "")
    if c.get("has_multiple_pets") or not c.get("pet_name"):
        # a fundraiser for the rescue as a whole, not for one dog: level 3 (organisation)
        return {"id": f"cuddly-{c['id']}", "tier": 3, "cc": cc, "name": org, "org": org, "status": "help",
                "photo": c["profile_photo"], "link": f"https://cuddly.com/donate/{c['id']}/{c.get('slug', '')}",
                "place": ", ".join(x for x in (c.get("city"), state) if x), "note": (c.get("title") or "")[:140],
                "need": need, "since": (c.get("activated_at") or "")[:10], "list": "help"}
    return {"id": f"cuddly-{c['id']}", "cc": cc, "name": (c.get("pet_name") or "")[:60], "breed": "", "sex": "",
            "age": "", "place": ", ".join(x for x in (c.get("city"), state) if x), "org": org, "status": "help",
            "photo": c["profile_photo"], "link": f"https://cuddly.com/donate/{c['id']}/{c.get('slug', '')}",
            "note": (c.get("title") or "")[:140], "need": need, "since": (c.get("activated_at") or "")[:10],
            "list": "help"}


def fetch(f):
    recs, url, pages = [], f"{API}?species={SPECIES}", 0
    while url and pages < MAX_PAGES:
        r = f.get(url, timeout=60)
        r.raise_for_status()
        d = r.json()
        pages += 1
        for c in d.get("data", []):
            x = to_record(c)
            if x:
                recs.append(x)
        cur = d.get("next_cursor")
        url = f"{API}?species={SPECIES}&cursor={cur}" if cur else None
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no fundraisers parsed")
    return recs
