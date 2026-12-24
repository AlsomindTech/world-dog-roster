"""Japan: Nagano Prefecture Animal Protection Centre (長野県動物愛護センター), small animals (rabbits, guinea pigs) that retire
from the centre's petting programme and look for a home.

One page of the prefecture lists them all: a heading with the name, a photo, then lines such as 動物種：うさぎ, 毛色, 性別, 生年月.
"""
import hashlib
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean, img_url
from scraper.words import not_offered

NAME = "長野県動物愛護センター（日本 長野縣）"
URL = "https://www.pref.nagano.lg.jp/dobutsuaigo/joto/inu-neko/syoudoubutsu.html"
COMPLETE = True
EXTRA = {}


def parse(html_text, base):
    out = []
    for h in BeautifulSoup(html_text, "lxml").find_all("h3"):
        name, facts, photo, lines = clean(h.get_text(" ")), {}, "", []
        for el in h.find_next_siblings():
            if el.name in ("h2", "h3"):
                break
            img = el.find("img")
            if img is not None and not photo:
                photo = img_url(img, base)
            text = clean(el.get_text(" "))
            m = re.match(r"(動物種|毛色|性別|生年月|備考)\s*[:：]\s*(.+)", text)
            if m:
                facts[m.group(1)] = m.group(2)
            lines.append(text)
        kind = kinds.kind_of([facts.get("動物種", "")])
        if not name or not kind or not_offered(name, " ".join(lines)):
            continue  # another heading, or an animal that has found a home
        sex = facts.get("性別", "")
        rec = {"id": "jp-nagano-" + hashlib.md5((name + facts.get("生年月", "")).encode()).hexdigest()[:10], "cc": "JP", "name": name[:40],
               "breed": facts["動物種"][:40], "color": facts.get("毛色", ""), "sex": "母" if "メス" in sex else "公" if "オス" in sex else "未標示",
               "age": facts.get("生年月", "")[:40], "place": "長野県 小諸市", "org": "長野県動物愛護センター", "status": "listed",
               "photo": urljoin(base, photo) if photo else "", "link": base, "note": facts.get("備考", "")[:100], "kind": kind}
        if "不妊" in sex or "去勢" in sex:
            rec["neutered"] = True
        out.append(rec)
    return out


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    r.encoding = "utf-8"  # the server does not say it, the page does
    return parse(r.text, r.url)
