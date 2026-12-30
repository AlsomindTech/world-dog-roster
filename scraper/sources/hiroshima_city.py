"""Japan: Hiroshima City Animal Welfare Centre (広島市動物愛護センター), the city's own centre: dogs and cats looking for new owners.

One page holds them all, under the headings 犬 and 猫: a small heading "8-10-1（椛）" or "No.8-11-10(あそび)" with the number and the
name, photos, and the lines "種類など: 雑種、2026年5月11日頃生まれ(推定)、茶、メス" and "性質など: ...". The heading also says 譲渡が決まりました or 申請中 when the animal
is taken. The animals have no pages of their own; the centre gives them only to people in Hiroshima City and Fuchu Town.
"""
import re

from scraper import ages, headings, titles
from scraper.species import pick
from scraper.words import not_offered

NAME = "広島市動物愛護センター（日本 廣島縣廣島市）"
URL = "https://www.city.hiroshima.lg.jp/living/pet-doubutsu/1021301/1026246/1023100.html"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same page: read once for both
OWN_PAGES = False  # one page for all animals: what it says about one of them says nothing about the others


def parse(html_text, base, today):
    out, tel = [], headings.phone(html_text)
    EXTRA["taken"] = 0
    for p in headings.parts(html_text, base, r"^\s*(?:No\.?\s*)?\d{1,2}\s*[-－‐]\s*\d{1,2}\s*[-－‐]\s*\d{1,3}\s*(?:[（(]|$)"):
        above = " ".join(p["under"][-1:])
        if not re.search(pick(r"犬", r"猫"), above) or re.search(pick(r"猫", r"犬"), above):
            continue
        m = re.match(r"\s*(?:No\.?\s*)?(\d+\s*[-－‐]\s*\d+\s*[-－‐]\s*\d+)\s*(?:[（(]\s*((?:[^（(）)]|[（(][^）)]*[）)])*?)\s*[）)])?\s*(.*)$", p["title"])  # "7-7-12（望（のぞみ））"
        ref, name, text = re.sub(r"\s*[－‐-]\s*", "-", m.group(1)), m.group(2) or "", " ".join(p["texts"])[:600]
        if m.group(3) and (titles.closed(m.group(3)) or not_offered(m.group(3))) or not_offered("", text):
            EXTRA["taken"] += 1
            continue
        kind = re.search(r"種類など\s*[:：]?\s*(.+?)(?=\s*(?:性質など|備考|$))", text)
        nature = re.search(r"性質など\s*[:：]?\s*(.+)$", text)
        facts = [x.strip() for x in re.split(r"[、，,]", kind.group(1))] if kind else []
        born = next((x for x in facts if re.search(r"年.*(?:生|頃)|\d\s*(?:歳|才|[かヶカヵケ]月)", x)), "")
        rest = [x for x in facts[1:] if x != born and not re.search(r"オス|メス|雄|雌|去勢|避妊", x)]
        rec = {"id": f"jp-hiroshimacity-{ref}", "cc": "JP", "name": (name or ref)[:40], "breed": facts[0][:40] if facts and facts[0] != born else "",
               "sex": headings.sex_ja(" ".join(facts)), "age": ages.plain(born, today) if born else "", "place": "広島県広島市", "org": "広島市動物愛護センター",
               "status": "listed", "photo": p["photos"][0] if p["photos"] else "", "link": base + (f"#{p['anchor']}" if p["anchor"] else ""),
               "link_kind": "shelter", "ref": ref, "note": (nature.group(1) if nature else "")[:100], "since": ""}
        if rest:
            rec["color"] = rest[0][:40]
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
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
