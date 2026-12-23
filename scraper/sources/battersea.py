"""United Kingdom: Battersea Dogs & Cats Home (London, Old Windsor, Brands Hatch) dogs for rehoming."""
import re

from scraper.common import cards
from scraper.species import pick

NAME = "Battersea Dogs & Cats Home（英國）"
URL = pick("https://www.battersea.org.uk/dogs/dog-rehoming-gallery",
           "https://www.battersea.org.uk/cats/cat-rehoming-gallery")
COMPLETE = True
EXTRA = {}
PROFILE = pick(r"^https://www\.battersea\.org\.uk/dogs/dog-rehoming-gallery/[a-z0-9-]+/?$",
               r"^https://www\.battersea\.org\.uk/cats/cat-rehoming-gallery/[a-z0-9-]+/?$")


def _age(parts):
    t = " ".join(parts)
    y = re.search(r"(\d+)\s*Years?", t)
    m = re.search(r"(\d+)\s*Months?", t)
    return (f"{y.group(1)}歲" if y else "") + (f"{m.group(1)}個月" if m else "")


def parse(html_text, base):
    out = []
    for link, c in cards(html_text, base, PROFILE).items():
        slug = link.rstrip("/").rsplit("/", 1)[-1]
        strings = max(c["anchors"], key=len) if c["anchors"] else []
        reserved = any(x.lower() == "reserved" for x in strings)
        rest = [x for x in strings if x.lower() not in ("reserved", "meet the dogs", "meet the cats")]
        name, breed, age = slug.replace("-", " ").title(), "", ""
        if rest:
            name = rest[0]
            ai = next((i for i, x in enumerate(rest) if x.startswith("Age")), None)
            if ai is not None:
                breed = " ".join(rest[1:ai])
                age = _age([x[3:] if x.startswith("Age") else x for x in rest[ai:]])
            elif len(rest) > 1:
                breed = rest[1]
        if breed and ":" in breed:  # 'Terrier: Staff Bull' -> 'Staff Bull Terrier'
            a, b = [x.strip() for x in breed.split(":", 1)]
            breed = f"{b} {a}"
        out.append({"id": f"gb-battersea-{slug}", "cc": "GB", "name": name[:60], "breed": breed,
                    "sex": "未標示", "age": age, "place": "", "org": "Battersea Dogs & Cats Home",
                    "status": "reserved" if reserved else "listed", "photo": c["img"], "link": link, "note": ""})
    return out


def fetch(f):
    recs, seen = [], set()
    for page in range(0, 40):
        u = URL if page == 0 else f"{URL}?page={page}"
        r = f.get(u, timeout=60)
        r.raise_for_status()
        got = [x for x in parse(r.text, r.url) if x["id"] not in seen]
        if not got:
            break
        for x in got:
            seen.add(x["id"])
            recs.append(x)
    EXTRA["pages"] = page
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
