"""Level 3: organisations with no single-dog list we can read (listed by hand in scraper/orgs.txt).

An organisation counts as valid only if its website opens today and shows a date within the last year
(or the server says the page changed within the last year).
"""
import datetime as dt
import email.utils
import os
import re

NAME = "組織名單（沒有單隻狗資料）"
URL = "https://github.com/AlsomindTech/world-dog-roster/blob/main/scraper/orgs.txt"
COMPLETE = True
EXTRA = {}
FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "orgs.txt")
MONTHS = {m: i + 1 for i, m in enumerate("january february march april may june july august september october "
                                         "november december".split())}
WALL = re.compile(r"just a moment|one moment, please|not a bot|attention required|access denied", re.I)


def newest_date(text, today):
    found = []
    for y, m, d in re.findall(r"(20\d\d)\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})", text):
        found.append((int(y), int(m), int(d)))
    for d, mon, y in re.findall(r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(20\d\d)\b", text):
        if mon.lower() in MONTHS:
            found.append((int(y), MONTHS[mon.lower()], int(d)))
    for mon, d, y in re.findall(r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(20\d\d)\b", text):
        if mon.lower() in MONTHS:
            found.append((int(y), MONTHS[mon.lower()], int(d)))
    best = ""
    for y, m, d in found:
        try:
            iso = dt.date(y, m, d).isoformat()
        except ValueError:
            continue
        if iso <= today and iso > best:
            best = iso
    return best


def fetch(f):
    today = dt.date.today().isoformat()
    year_ago = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    recs, left_out = [], {}
    for line in open(FILE, encoding="utf-8"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cc, kind, name, url, note = [x.strip() for x in line.split("|", 4)]
        try:
            r = f.get(url, timeout=45, retries=1)
        except Exception as e:
            left_out[name] = f"打不開：{type(e).__name__}"
            continue
        title = re.search(r"<title[^>]*>(.*?)</title>", r.text[:20000], re.S | re.I)
        if r.status_code != 200 or WALL.search(title.group(1) if title else ""):
            left_out[name] = f"打不開或需要通過防機器人檢查（{r.status_code}）"
            continue
        newest = newest_date(re.sub(r"<[^>]+>", " ", r.text), today)
        if not newest and r.headers.get("last-modified"):
            try:
                newest = email.utils.parsedate_to_datetime(r.headers["last-modified"]).date().isoformat()
            except Exception:
                pass
        if not newest or newest < year_ago:
            left_out[name] = f"一年內沒有看到更新（最新日期 {newest or '找不到'}）"
            continue
        recs.append({"id": "org-" + re.sub(r"[^a-z0-9]+", "-", url.split("//", 1)[-1].lower()).strip("-"),
                     "tier": 3, "cc": cc, "name": name, "org": name, "list": kind, "status": "listed",
                     "photo": "", "link": url, "note": note, "since": newest})
    EXTRA.update({"valid": len(recs), "left_out": left_out})
    return recs
