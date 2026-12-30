"""Japan: Kumamoto City Animal Welfare Centre (熊本市動物愛護センター), the city's own centre: dogs looking for new owners.

Ten names a page on the city's site; sex, age, build and character stand only on each dog's own page, so every page is
opened. A dog that is on trial or has found a home stays on the list with that written behind its name; it is left out.
"""
import re

from bs4 import BeautifulSoup

from scraper import headings, ownpage, titles
from scraper.common import img_url
from scraper.sources import cardlist
from scraper.words import not_offered

NAME = "熊本市動物愛護センター（日本 熊本縣熊本市）"
URL = "https://www.city.kumamoto.jp/dynamic/doubutuaigo/hpkiji/pub/SearchList.aspx?c_id=3&kbn=jdog"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # they are all opened here
HREF = r"/hpkiji/pub/detail\.aspx\?(?=.*\bid=\d+)(?=.*\bkbn=jdog)"


def name_fix(name):
    name = re.sub(r"[～~].*$|\s+(?:雑種|ミックス)$|\s*NEW\s*$", "", name, flags=re.I)
    return re.sub(r"^【[^】]*】\s*", "", name).strip() or name, ""


def details(html_text, base, rec):
    """The facts and the photo of a dog's own page, written into rec."""
    rec.update(headings.facts_ja(html_text))
    photos = [img_url(x, base) for x in BeautifulSoup(html_text, "lxml").find_all("img")]
    photos = [x for x in photos if re.search(r"/kiji\d+/[^/]+\.(?:jpe?g|png|webp)$", x, re.I)]
    big = [x for x in photos if "_up_" in x]
    if big or photos:
        rec["photo"] = (big or photos)[0]


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=URL + "&pg={n}", max_pages=30, cc="JP", org="熊本市動物愛護センター",
                                      place="熊本県熊本市", idp="jp-kumamotocity", key_from_query=True, all_dogs=True)
    out, taken = [], 0
    for r in recs:
        r["id"] = "jp-kumamotocity-" + re.search(r"[?&]id=(\d+)", r["link"]).group(1)
        said = f"{r['name']} {r['note']}"  # everything that stands in the list about this dog
        r["name"], r["note"] = name_fix(r["name"])[0], ""
        if titles.closed(said) or not_offered("", said):
            taken += 1
            continue
        try:
            g = f.get(r["link"], timeout=60)
        except PermissionError:
            raise
        except Exception:
            out.append(r)  # the page did not open: the dog stays with what the list says
            continue
        if ownpage.read(g, r["link"], r["name"]) or any(titles.closed(x) for x in ownpage.near_name(g.text, r["name"])[:4]):
            taken += 1
            continue
        details(g.text, g.url, r)
        out.append(r)
    EXTRA.update(pages=pages, taken=taken)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return out
