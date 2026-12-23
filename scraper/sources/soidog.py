"""Thailand: Soi Dog Foundation (Phuket) dogs for adoption."""
import re

from scraper.common import cards
from scraper.species import pick

NAME = "Soi Dog Foundation（泰國普吉島）"
URL = pick("https://www.soidog.org/adopt-a-dog",
           "https://www.soidog.org/adopt-a-cat")
COMPLETE = True
EXTRA = {}
PROFILE = r"^https://www\.soidog\.org/adopt/[a-z0-9-]+-\d+/?$"
COUNTRY_ZH = {"united states": "美國", "canada": "加拿大", "united kingdom": "英國", "germany": "德國",
              "netherlands": "荷蘭", "france": "法國", "switzerland": "瑞士", "australia": "澳洲"}


def _age(t):
    y = re.search(r"(\d+)\s*year", t)
    m = re.search(r"(\d+)\s*month", t)
    return (f"{y.group(1)}歲" if y else "") + (f"{m.group(1)}個月" if m else "")


def parse(html_text, base):
    out = []
    for link, c in cards(html_text, base, PROFILE).items():
        slug = link.rstrip("/").rsplit("/", 1)[-1]
        name = c["title"] or re.sub(r"-\d+$", "", slug).replace("-", " ").title()
        txt = c["text"]
        sex = "公" if re.search(r"\bMale\b", txt) else ("母" if re.search(r"\bFemale\b", txt) else "未標示")
        size = re.search(r"\b(?:Male|Female),\s*(Small|Medium|Large|Extra Large)\b", txt)
        age_m = re.search(r"\d+\s+years?(?:\s+and\s+\d+\s+months?)?|\d+\s+months?", txt)
        abroad = re.search(r"Already in ([A-Za-z ]+?)(?:\s*$|\s{2,}|\s+Learn|\s+\d)", txt)
        notes = []
        place = "Phuket"
        if size:
            notes.append({"Small": "小型（11 公斤以下）", "Medium": "中型（11–24 公斤）", "Large": "大型（25–30 公斤）",
                          "Extra Large": "特大型（30 公斤以上）"}[size.group(1)])
        if abroad:  # the dog has already flown to a partner country and waits for adoption there
            place = abroad.group(1).strip()
            notes.append(f"Already in {place}")
        note = "｜".join(notes)
        status = "reserved" if re.search(r"\b(reserved|on hold|adoption pending)\b", txt, re.I) else "listed"
        out.append({"id": f"th-soidog-{slug}", "cc": "TH", "name": name[:60], "breed": "", "sex": sex,
                    "age": _age(age_m.group(0)) if age_m else "", "place": place, "org": "Soi Dog Foundation",
                    "status": status, "photo": c["img"], "link": link, "note": note})
    return out


def fetch(f):
    recs, seen = [], set()
    for page in range(0, 60):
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
