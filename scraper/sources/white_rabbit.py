"""France: Association White Rabbit, animals retired from laboratories: rabbits, rats, mice, hamsters, gerbils, guinea pigs.

Each entry of the list carries its kind and its state as marks: adoption (kept), adopted, only looking for a sponsor.
"""
import re

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean

NAME = "Association White Rabbit（法國，實驗室退役動物）"
URL = "https://www.white-rabbit.org/nos-animaux/"
COMPLETE = True
EXTRA = {}
KIND = {"lapin": "rabbit", "souris": "mouse", "rat": "rat", "hamster": "hamster", "gerbille": "gerbil", "cochoninde": "guinea_pig", "furet": "ferret", "poisson": "fish"}


def list_cards(html_text):
    out = []
    for card in BeautifulSoup(html_text, "lxml").select(".animal_profile[class*=animal_status-]"):
        marks = " ".join(card.get("class"))
        a = card.select_one('a[href*="/animal/"]')
        head = card.select_one(".elementor-heading-title")
        if a is None or head is None or "animal_status-adoption " not in marks + " " or re.search(r"animal_status-adopte", marks):
            continue
        what = (re.search(r"animal_specie-([a-z]+)", marks) or [None, ""])[1]
        lines = [clean(x.get_text(" ")) for x in card.select(".elementor-widget-text-editor")]
        img = card.find("img")
        out.append({"id": "fr-whiterabbit-" + a["href"].rstrip("/").rsplit("/", 1)[1], "cc": "FR", "name": clean(head.get_text(" "))[:60], "breed": "",
                    "sex": "未標示", "age": "", "place": "France", "org": "Association White Rabbit", "status": "listed",
                    "photo": (img.get("src") or "") if img is not None else "", "link": a["href"], "note": " ".join(lines)[:140],
                    "kind": KIND.get(what) or kinds.kind_of([what, clean(card.get_text(" "))], "small")})
    return out


def fetch(f):
    recs = {}
    for n in range(1, 11):
        r = f.get(URL if n == 1 else f"{URL}page/{n}/", timeout=60)
        if r.status_code == 404 and n > 1:
            break
        r.raise_for_status()
        new = {x["id"]: x for x in list_cards(r.text) if x["id"] not in recs}
        if not new:
            break
        recs.update(new)
    for rec in recs.values():  # sex and birth stand on the animal's own page
        try:
            r = f.get(rec["link"], timeout=40, retries=1)
            r.raise_for_status()
        except Exception:
            continue
        text = clean(BeautifulSoup(r.text, "lxml").get_text(" "))
        m = re.search(r"\bSexe\s+(Mâles?|Femelles?)\b", text)
        rec["sex"] = {"M": "公", "F": "母"}[m.group(1)[0]] if m else rec["sex"]
        m = re.search(r"\bNaissance\s+((?:\d{1,2}(?:er)?\s+)?(?:\w+\s+)?20\d\d)\b", text)
        rec["age"] = f"born {m.group(1)}" if m else ""
    EXTRA["listed"] = len(recs)
    if not recs:
        raise RuntimeError("no animals parsed")
    return list(recs.values())
