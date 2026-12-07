"""Taiwan: 金汪汪流浪動物家園 (CAWIA, New Taipei). Dogs waiting for adoption; dogs looking for sponsors go to the help list."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import clean

NAME = "金汪汪流浪動物家園（新北三芝）"
URL = "https://www.cawia.org/component/zoo/advanced-search/23.html?Itemid=212"
SPONSOR = "https://www.cawia.org/component/zoo/advanced-search/22.html?Itemid=211"
ADOPTED_PAGE = "https://www.cawia.org/dogs/%E6%89%BE%E5%88%B0%E5%B9%B8%E7%A6%8F%E7%9A%84%E5%AE%B6.html"  # 找到幸福的家
COMPLETE = True
EXTRA = {}


def parse(html_text, base, kind):
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for card in soup.select("div.teaser-item"):
        a = card.select_one("a[href*='/dog/']")
        img = card.select_one("img[src*='/media/zoo/']")
        if not a:  # a dog with no photo is kept (lower tier)
            continue
        link = urljoin(base, a["href"])
        meta = [clean(li.get_text()) for li in card.select("li.element")]
        num = next((x.lstrip("# ").strip() for x in meta if x.startswith("#")), "")
        sex = next((x for x in meta if x in ("公", "母")), "")
        age = next((x for x in meta if "歲" in x), "")
        name = clean(a.get("title") or a.get_text())
        rec = {"id": f"tw-cawia-{num or link.rsplit('/', 1)[-1]}", "cc": "TW", "name": name[:60], "breed": "",
               "sex": sex, "age": age, "place": "新北市三芝", "org": "金汪汪流浪動物家園", "status": "listed",
               "photo": urljoin(base, img["src"]) if img else "", "link": link, "note": ""}
        if kind == "help":
            rec.update({"id": rec["id"] + "-sponsor", "status": "help", "list": "help",
                        "note": "園區長住狗，徵求每月助養（您認我養）"})
        out.append(rec)
    return out


TOTAL = re.compile(r"全部符合項目\s*[:：]\s*(\d+)")


def _read(f, url, kind):
    """All pages of one list. Returns (dogs, total the site says it has, dog cards without a photo)."""
    recs, seen, total, no_photo, pages = [], set(), None, 0, []
    for page in range(1, 60):
        r = f.get(url if page == 1 else f"{url}&page={page}", timeout=60)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        if total is None:
            m = TOTAL.search(soup.get_text(" "))
            total = int(m.group(1)) if m else None
        cards = [c for c in soup.select("div.teaser-item") if c.select_one("a[href*='/dog/']")]
        no_photo += sum(1 for c in cards if not c.select_one("img[src*='/media/zoo/']"))
        parsed = parse(r.text, r.url, kind)
        got = [x for x in parsed if x["id"] not in seen]
        pages.append([page, len(cards), len(parsed), len(got)])  # page, dog cards, read, new
        if not got:
            break
        for x in got:
            seen.add(x["id"])
            recs.append(x)
    EXTRA[f"{kind}_pages"] = pages
    return recs, total, no_photo


def _read_all(f, url, kind):
    """The site's list order can shift between page requests, so a dog may show on two pages and another on none.
    Read the list again (up to 3 times in all) until every dog the site counts has been seen."""
    recs, total, no_photo = _read(f, url, kind)
    found = {x["id"]: x for x in recs}
    passes = 1
    while total and len(found) < total and passes < 3:
        more, total2, _ = _read(f, url, kind)
        passes += 1
        before = len(found)
        found.update({x["id"]: x for x in more if x["id"] not in found})
        total = total2 or total
        if len(found) == before:
            break
    return list(found.values()), total, no_photo, passes


def fetch(f):
    adopt, adopt_total, adopt_np, adopt_passes = _read_all(f, URL, "adopt")
    help_all, help_total, help_np, help_passes = _read_all(f, SPONSOR, "help")
    names = {x["name"] for x in adopt}
    help_ = [x for x in help_all if x["name"] not in names]  # a dog open for adoption stays in the adoption list only
    # the site's own totals, to show that every dog on its lists was read
    EXTRA.update({"adopt": len(adopt), "adopt_site_total": adopt_total, "adopt_no_photo": adopt_np,
                  "sponsor_read": len(help_all), "sponsor_site_total": help_total, "sponsor_no_photo": help_np,
                  "sponsor_also_for_adoption": len(help_all) - len(help_), "sponsor": len(help_),
                  "adopt_passes": adopt_passes, "sponsor_passes": help_passes})
    if not adopt:
        raise RuntimeError("no dogs parsed")
    return adopt + help_


def adopted_names(html_text, months):
    """Names on the 找到幸福的家 page marked 'YYYY-MM已送養' in one of the given months."""
    soup = BeautifulSoup(html_text, "lxml")
    out = {}
    for a in soup.select("a.el-item"):
        title = a.select_one(".el-title")
        m = re.search(r"(\d{4}-\d{2})\s*已送養", a.get_text(" "))
        if title and m and m.group(1) in months:
            name = clean(title.get_text())
            out[name] = None if name in out else m.group(1)  # a name seen twice is not trusted
    return {k: v for k, v in out.items() if v}


def confirm_adopted(f, gone):
    """Dogs that left the adoption list: adopted only if the 找到幸福的家 page lists the same name as
    '已送養' this month or last month, and that name belongs to only one dog that left. Returns {id: proof}."""
    import datetime as dt
    today = dt.date.today()
    last = (today.replace(day=1) - dt.timedelta(days=1))
    months = {today.strftime("%Y-%m"), last.strftime("%Y-%m")}
    r = f.get(ADOPTED_PAGE, timeout=60)
    r.raise_for_status()
    names = adopted_names(r.text, months)
    count = {}
    for x in gone:
        count[x.get("name")] = count.get(x.get("name"), 0) + 1
    return {x["id"]: f"金汪汪「找到幸福的家」：{names[x['name']]} 已送養" for x in gone
            if x.get("name") in names and count[x["name"]] == 1}
