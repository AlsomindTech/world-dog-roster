"""Germany: Tierheim Dresden, the City of Dresden's own animal home: dogs and cats looking for a home.

One page of the city's site: a heading with the name, the number ("H/158/2026"), lines such as "Geschlecht: männlich / kastriert: nein",
"geboren: ca. 2022/2023", "im Tierheim seit: 17.11.2026", and the story. A photo can stand before or after its text, so it is found by
its caption or file name. Animals that the page offers for private owners ("von privat") are not in the home and are left out.
"""
import re

from bs4 import BeautifulSoup

from scraper import headings
from scraper.common import clean, img_url
from scraper.species import pick
from scraper.words import TODAY, not_offered, story_note

NAME = "Tierheim Dresden（德國 德勒斯登市）"
URL = "https://www.dresden.de/de/rathaus/aemter-und-einrichtungen/unternehmen/111/01/" + pick("hunde.php", "katzen.php")
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # one page for all animals: what it says about one of them says nothing about the others
NUMBER = re.compile(r"\b([A-Z]{1,2})\s*/?\s*(\d{1,4})\s*/\s*(\d{1,4})\b")
FACT = re.compile(r"geschlecht|männlich|weiblich|kastriert|geb\b|geb\.|geboren|schulterh|im tierheim seit|abgabe|fundtier|sicherstellung|rasse|©|tierheim dresden|gewicht|farbe|alter|chip", re.I)
PRIVATE = re.compile(r"von privat", re.I)


def figures(soup, base):
    """[(caption, address)] of the page's pictures."""
    out = []
    for i in soup.find_all("img"):
        src, fig = img_url(i, base), i.find_parent("figure")
        cap = fig.find(class_="subtitle") if fig is not None else None
        if src:
            out.append((clean(cap.get_text(" ")) if cap is not None else "", src))
    return out


def parse(html_text, base):
    pictures = figures(BeautifulSoup(html_text, "lxml"), base)
    parts = [p for p in headings.parts(html_text, base, r".")]
    ours = [p for p in parts if NUMBER.search(" ".join(p["texts"][:12])) and not any(PRIVATE.search(x) for x in p["under"] + [p["title"]])]
    names = {p["title"].lower() for p in ours}
    out, EXTRA["taken"] = [], 0
    for p in ours:
        name = p["title"]
        at = next(i for i, x in enumerate(p["texts"]) if NUMBER.search(x))
        texts = p["texts"][at:]
        labels = [x for x in p["texts"] if len(x) <= 45]
        if not_offered(name) or any(not_offered("", x) for x in labels) or TODAY.search(" ".join(texts)[:500]):
            EXTRA["taken"] += 1
            continue
        said = " ".join(texts)[:700]
        ref = "/".join(NUMBER.search(texts[0]).groups())
        breed = next((re.sub(r"^rasse\s*:\s*", "", x, flags=re.I) for x in texts[1:7] if re.match(r"rasse\s*:", x, re.I) or not FACT.search(x)), "")
        born = re.search(r"geb(?:oren|urtsjahr|\.)?\s*:?\s*(?:ca\.?\s*)?((?:\d{1,2}\.)?(?:\d{1,2}[./])?(?:19|20)\d\d)", said, re.I)
        came = re.search(r"im tierheim seit\s*:?\s*(\d{1,2})\.(\d{1,2})\.(20\d\d)", said, re.I)
        sex = re.search(r"\b(männlich|weiblich|rüde|hündin|kater|katze)\b", said, re.I)
        sex = "未標示" if not sex else "公" if sex.group(1).lower() in ("männlich", "rüde", "kater") else "母"
        if sex != "未標示" and re.search(r"kastriert\s*:?\s*ja|,\s*kastriert\b(?!\s*:?\s*nein)", said, re.I):
            sex += "（已結紮）"
        key = name.lower()
        photo = next((u for c, u in pictures if c.lower() == key), "") or next((u for c, u in pictures if key in u.rsplit("/", 2)[-2].lower()), "")
        photo = photo or next((u for c, u in pictures if u in p["photos"] and c.lower() not in names - {key}), "")
        story = next((x for x in texts if len(x) > 80), "")
        if story[:1].islower():  # the name stands before it in bold letters
            story = f"{name} {story}"
        out.append({"id": "de-dresden-" + re.sub(r"\W+", "-", ref).lower(), "cc": "DE", "name": name[:40], "breed": breed[:60] if len(breed) <= 60 else "", "sex": sex,
                    "age": "born " + born.group(1) if born else "", "place": "Dresden", "org": "Tierheim Dresden (Landeshauptstadt Dresden)", "status": "listed",
                    "photo": photo, "link": base, "link_kind": "shelter", "ref": ref, "contact": "0351-4520352", "note": story_note(story),
                    "since": f"{came.group(3)}-{int(came.group(2)):02d}-{int(came.group(1)):02d}" if came else ""})
    return out


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs = parse(r.text, r.url)
    if not recs:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
