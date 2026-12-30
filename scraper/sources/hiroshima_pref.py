"""Japan: Hiroshima Prefecture Animal Welfare Centre (広島県動物愛護センター), the prefecture's own centre: dogs looking for new owners.

One page holds them all: a heading "管理番号：1HD20260219（111）", a photo (its description is often the dog's name) and a line
such as "雌（避妊済）、推定1.5歳（令和8年12月16日現在）". The dogs have no pages of their own: people ask the centre with the number.
A heading that says 現在トライアル中 or 譲渡決定 is left out ("２週間のトライアル必須" is a rule for everybody, not a dog on trial).
"""
import re

from scraper import ages, headings, titles
from scraper.words import not_offered

NAME = "広島県動物愛護センター（日本 廣島縣）"
URL = "https://www.pref.hiroshima.lg.jp/site/apc/jouto-rebreed-dog-list.html"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # one page for all dogs: what it says about one of them says nothing about the others
NO_NAME = re.compile(r"譲渡|写真|画像|子犬|番|\d|^犬$|^$")  # descriptions of a photo that are no name
AGE = re.compile(r"((?:推定|約)?\s*\d+(?:\.\d+)?\s*(?:[～~〜-]\s*\d+(?:\.\d+)?\s*)?(?:歳|才|[かヶカヵケ]月|週)(?:\s*\d+\s*[かヶカヵケ]月)?)(?:[^、／/（(]{0,4}[（(]([^）)]*)現在[）)])?")


def parse(html_text, base, today):
    out, tel = [], headings.phone(html_text)
    EXTRA["taken"] = 0
    for p in headings.parts(html_text, base, r"管理番号"):
        m = re.search(r"管理番号\s*[:：]?\s*([0-9A-Za-zＡ-Ｚ-]{5,})\s*(?:[（(]\s*(\d+)\s*[）)])?\s*([^※【]*)", p["title"])
        if not m:
            continue
        ref, name, text = m.group(1), m.group(3).strip(" 　「」"), " ".join(p["texts"])[:400]  # after the last dog the page goes on
        if not name and p["alts"] and not NO_NAME.search(p["alts"][0]):
            name = p["alts"][0]
        if not_offered(p["title"], text) or titles.closed(p["title"]) or any(titles.closed(x) for x in p["texts"] if len(x) <= 30):
            EXTRA["taken"] += 1
            continue
        age = AGE.search(text)
        rec = {"id": f"jp-hiroshimapref-{ref.lower()}", "cc": "JP", "name": (name or ref)[:40], "breed": "", "sex": headings.sex_ja(text[:80]),
               "age": ages.since_then(age.group(1), ages.day(age.group(2) or ""), today) if age else "", "place": "広島県", "org": "広島県動物愛護センター",
               "status": "listed", "photo": p["photos"][0] if p["photos"] else "", "link": base + (f"#{p['anchor']}" if p["anchor"] else ""),
               "link_kind": "shelter", "ref": ref + (f"（{m.group(2)}）" if m.group(2) else ""), "note": "",
               "since": ages.day(text[text.find("デビュー日"):][:40]) if "デビュー日" in text else ""}
        if not name:
            rec["name_placeholder"] = True
        if tel:
            rec["contact"] = tel
        out.append(rec)
    return out


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs = parse(r.text, r.url, ages.today())
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
