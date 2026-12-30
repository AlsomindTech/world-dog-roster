"""Australia: Campbelltown Animal Care Facility, Campbelltown City Council's own shelter in Sydney: dogs, cats and other animals.

The council's page has a card for every animal: photo, name and "Gender: Male / Breed: Akita X American Staffordshire / DOB: 19/7/2025",
with a page for each. The breed tells the kind: cats are "Domestic Short Hair". The further pages are asked for as in opencities.py.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds, opencities
from scraper.common import clean, img_url
from scraper.species import CAT, OTHER
from scraper.words import not_offered

NAME = "Campbelltown Animal Care Facility（澳洲 雪梨坎貝爾敦市）"
URL = "https://www.campbelltown.nsw.gov.au/Animals-and-Pets/Animals-For-Adoption"
COMPLETE = True
EXTRA = {}
CATS = re.compile(r"\b(?:domestic|dsh|dmh|dlh|cat|kitten|ragdoll|siamese|burmese|persian|bengal|maine coon|russian blue|sphynx|tonkinese|birman|(?:british|exotic) short ?hair)\b", re.I)
OTHERS = re.compile(r"\b(?:rabbits?|bunny|guinea ?pigs?|birds?|parrots?|cockatiels?|budg\w+|galah|ferrets?|chickens?|hens?|roosters?|ducks?|goats?|sheep|pigs?|hor(?:se|ses)|pony|turtles?|rats?|mice|mouse)\b", re.I)


def parse(html_text, base):
    soup, out, n = BeautifulSoup(html_text, "lxml"), [], 0
    for item in soup.select(".list-item-container"):
        a, h = item.select_one("a[href]"), item.select_one(".list-item-title")
        if a is None or h is None:
            continue
        n += 1
        text = " / ".join(clean(x) for p in item.select("p") for x in p.stripped_strings)
        fact = lambda label: next(iter(re.findall(label + r"\s*:\s*([^/]+(?:/\d+/\d+)?)", text, re.I)), "").strip()  # noqa: E731
        breed, name = fact("Breed"), clean(h.get_text())
        kind = "other" if OTHERS.search(breed) else "cat" if CATS.search(breed) else "dog"
        if kind != ("other" if OTHER else "cat" if CAT else "dog") or not_offered(name, text):
            continue
        born = re.search(r"(\d{1,2})/(\d{1,2})/((?:19|20)\d\d)", fact("DOB"))
        img = item.find("img")
        rec = {"id": "au-campbelltown-" + re.sub(r"[^a-z0-9]+", "-", a["href"].rstrip("/").rsplit("/", 1)[-1].lower()).strip("-"), "cc": "AU", "name": name[:40],
               "breed": breed[:60], "sex": {"male": "公", "female": "母"}.get(fact("Gender").lower().split(" ")[0], "未標示"),
               "age": f"born {born.group(1)}.{born.group(2)}.{born.group(3)}" if born else "", "place": "Campbelltown, New South Wales",
               "org": "Campbelltown Animal Care Facility (Campbelltown City Council)", "status": "available",
               "photo": img_url(img, base) if img is not None else "", "link": urljoin(base, a["href"]), "ref": next(iter(re.findall(r"-(\d{4,})$", a["href"])), ""), "note": "", "since": ""}
        if OTHER:
            rec["kind"] = kinds.kind_of([breed])
        out.append(rec)
    said = re.search(r"(\d+)\s*Result\(s\) Found", clean(soup.get_text(" ")), re.I)
    return out, n, int(said.group(1)) if said else 0


def fetch(f):
    return opencities.pages(f, URL, EXTRA, parse)
