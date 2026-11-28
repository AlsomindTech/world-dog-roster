"""Quick check of every source: read the first page with the real reader and report what came back.

Writes probe-out/report.txt. Run it from the Actions page (probe-sources) at any time; it takes a few minutes.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402
from scraper.sources import battersea, jmty, rescueme, soidog, tailharbor  # noqa: E402

OUT = "probe-out"
os.makedirs(OUT, exist_ok=True)
f = Fetcher(delay=1.0)
lines = []


def log(s):
    print(s, flush=True)
    lines.append(s)


def check(name, fn):
    t = time.time()
    try:
        n, photos, total, sample = fn()
        log(f"OK   {name}: first page {n} dogs, {photos} with photo, site total {total if total is not None else '-'}"
            f" ({time.time() - t:.0f}s) e.g. {sample}")
    except Exception as e:
        log(f"FAIL {name}: {type(e).__name__}: {str(e)[:200]}")


def tw():
    r = f.get("https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL&$top=1000&$skip=0",
              timeout=180)
    r.raise_for_status()
    dogs = [x for x in r.json() if x.get("animal_kind") == "狗" and x.get("animal_status") == "OPEN"]
    return len(dogs), sum(1 for x in dogs if x.get("album_file")), None, dogs[0].get("shelter_name") if dogs else ""


def moco():
    r = f.get("https://data.montgomerycountymd.gov/resource/e54u-qx42.json?$limit=5000")
    r.raise_for_status()
    dogs = [x for x in r.json() if (x.get("animaltype") or "").upper() == "DOG"]
    return len(dogs), sum(1 for x in dogs if x.get("url")), len(dogs), dogs[0].get("petname") if dogs else ""


def rm():
    r = f.get("https://dog.rescueme.org/California", timeout=90)
    r.raise_for_status()
    recs = rescueme.parse(r.text, "US")
    return len(recs), sum(1 for x in recs if x["photo"]), None, recs[0]["name"] if recs else ""


def jm():
    r = f.get(jmty.URL, timeout=60)
    r.raise_for_status()
    recs = jmty.parse(r.text, r.url)
    m = re.search(r"全([\d,]+)件", r.text)
    return len(recs), sum(1 for x in recs if x["photo"]), m.group(1) if m else None, recs[0]["name"][:20] if recs else ""


def sd():
    r = f.get(soidog.URL, timeout=60)
    r.raise_for_status()
    recs = soidog.parse(r.text, r.url)
    return len(recs), sum(1 for x in recs if x["photo"]), None, recs[0]["name"] if recs else ""


def bt():
    r = f.get(battersea.URL, timeout=60)
    r.raise_for_status()
    recs = battersea.parse(r.text, r.url)
    m = re.search(r"([\d,]+)\s+matches", r.text)
    return len(recs), sum(1 for x in recs if x["photo"]), m.group(1) if m else None, recs[0]["name"] if recs else ""


def th():
    total_all, first = 0, None
    for cc, slug in tailharbor.COUNTRY_SLUG.items():
        r = f.get(f"https://tailharbor.eu/adopt/{slug}/dogs", timeout=90)
        r.raise_for_status()
        animals, total = tailharbor.parse_page(r.text)
        total_all += total or 0
        if first is None and animals:
            recs = [x for x in (tailharbor.to_record(a, cc) for a in animals) if x]
            first = (len(recs), sum(1 for x in recs if x["photo"]), recs[0]["name"] if recs else "")
    return first[0], first[1], f"{total_all} (all countries)", first[2]


for name, fn in [("Taiwan MOA", tw), ("Montgomery County", moco), ("Rescue Me (California)", rm),
                 ("Jimoty Japan", jm), ("Soi Dog", sd), ("Battersea", bt), ("TailHarbor Europe", th)]:
    check(name, fn)

with open(f"{OUT}/report.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("requests made:", f.count)
