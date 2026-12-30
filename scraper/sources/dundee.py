"""UK: Brown Street Kennels, Dundee City Council's own kennels for stray dogs (Scotland).

One page holds them all: a photo and a text per dog ("Meet Teddy – Looking for His Forever Home", "Breed: Lurcher | Age: 1 year old").
"""
import re

from bs4 import BeautifulSoup

from scraper.common import clean, img_url
from scraper.sources.cardiff import NUMBER, breed_in
from scraper.words import not_offered, story_note

NAME = "Brown Street Kennels（英國 蘇格蘭丹地市）"
URL = "https://www.dundeecity.gov.uk/service-area/neighbourhood-services/brown-street-kennels/dogs_available"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # the dogs have no pages of their own
AGE = re.compile(rf"\b(\d{{1,2}}|{'|'.join(NUMBER)})(?:[\s-]and[\s-]a[\s-]half)?[\s-]*(year|month|week)s?\b", re.I)


def parse(html_text, base):
    soup, out, n = BeautifulSoup(html_text, "lxml"), [], 0
    for row in soup.select(".views-row"):
        img, body = row.select_one(".views-field-field-dog-image img"), row.select_one(".views-field-body")
        if body is None:
            continue
        n += 1
        lines = [clean(x) for x in body.stripped_strings]
        text = " ".join(lines)
        mark = row.select_one(".views-field-field-dog-show-rehomed-icon")
        if (mark is not None and (mark.get_text(strip=True) or mark.find("img") is not None)) or not_offered("", lines[0] if lines else ""):
            continue
        said = (clean(img.get("alt")) if img is not None else "") + " | " + text
        name = re.search(r"\b(?:Meet|Say hello to|This is|I(?:'|’)?m)\s+([A-Z][\w'’]+)", text)
        name = name.group(1) if name else clean(said.split(",")[0])[:30]
        photo = img_url(img, base) if img is not None else ""
        ref = re.search(r"/(\d{4,6})\D", photo)
        fact = lambda label: next(iter(re.findall(label + r"\s*:\s*([^|]+)", said)), "").strip()  # noqa: E731
        sex = re.search(r"\b(?:(female|girl|she|her)|(male|boy|he|his))\b", said, re.I)
        age = AGE.search(said)
        out.append({"id": "gb-dundee-" + (ref.group(1) if ref else re.sub(r"\W+", "-", name.lower())), "cc": "GB", "name": name[:40], "breed": fact("Breed")[:60] or breed_in(text),
                    "sex": "未標示" if not sex else "母" if sex.group(1) else "公", "age": f"{NUMBER.get(age.group(1).lower(), age.group(1))} {age.group(2).lower()}s" if age else "",
                    "place": "Dundee, Scotland", "org": "Brown Street Kennels (Dundee City Council)", "status": "listed", "photo": photo, "link": base, "link_kind": "shelter",
                    "ref": ref.group(1) if ref else name, "contact": "01382 432100", "note": story_note(next((x.strip("\u200b") for x in lines[1:] if len(x) > 60 and "|" not in x), "")), "since": ""})
    said_n = re.search(r"We have\s*(\d+)\s*dogs? available", clean(soup.get_text(" ")), re.I)
    return out, n, int(said_n.group(1)) if said_n else 0


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs, n, said = parse(r.text, r.url)
    EXTRA.update(read=n, said=said)
    if n < said:
        raise RuntimeError(f"{n} of {said} dogs read")
    if not n:
        raise RuntimeError("no dogs parsed")
    return recs
