"""Taiwan: Taiwan Rabbit Saving Association (社團法人台灣愛兔協會), rabbits and guinea pigs living in its homes in Taipei
and Kaohsiung.

The lists of the two homes give the animals; whether one is offered is written only on its own page (送養狀態: 已開放領養,
限定資格領養 for experienced keepers, 幼兔不送養, 未開放領養 ...), so every page is opened and only the first two are kept.
Animals that found a home or died are moved by the association to lists of their own (已成功送養, 天使的家), which are not read.
"""
import collections
import re

from bs4 import BeautifulSoup

from scraper.common import cards, clean
from scraper.sources import cardlist
from scraper.words import not_offered

NAME = "社團法人台灣愛兔協會（台灣 台北、高雄）"
URL = "https://www.loverabbit.org/products/all/1"  # the page people open; the lists read are in HOMES
HOMES = (("台北", "https://www.loverabbit.org/products/1/{n}"), ("高雄", "https://www.loverabbit.org/products/5/{n}"))
COMPLETE = True
EXTRA = {}
HREF = r"loverabbit\.org/products_detail/\d+$"
SEX = {"男": "公", "女": "母", "公": "公", "母": "母"}
OPEN = ("已開放", "開放", "限定資格")


def field(text, label):
    """The value of a line such as 兔兔品種 : 道奇兔 (also 鼠鼠性別, 其它備註)."""
    m = re.search(label + r"\s*[:：]\s*([^\s:：]+)", text)
    return m.group(1).strip("。；;,，") if m else ""


def list_cards(html_text, base, home):
    """{link: record} from one list page, with what the card shows."""
    out = {}
    for c in cards(html_text, base, HREF).values():
        text = clean(c.get("text"))
        title = cardlist.pick_name(c)
        if not title:
            continue
        num = c["link"].rsplit("/", 1)[1]
        name = re.split(r"\s*[-－–(（]", title)[0].strip() or title
        out[c["link"]] = {"id": f"tw-loverabbit-{num}", "cc": "TW", "name": name[:60], "breed": field(text, "品種"),
                          "sex": SEX.get(field(text, "性別")[:1], "未標示"), "age": "", "place": home, "org": "台灣愛兔協會",
                          "status": "listed", "photo": cardlist.photo_of(c, base), "link": c["link"], "ref": num, "note": text[:100]}
    return out


def add_page(rec, html_text):
    """Fill in the record from the animal's own page. Returns the words of its 送養狀態 line ("" when there is none)."""
    soup = BeautifulSoup(html_text, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = clean(soup.get_text(" "))
    m = re.search(r"送養狀態\s*[:：]\s*(\S+)", text)
    if not m:
        return ""
    about = text[max(0, m.start() - 40):m.end() + 400].split("DETAIL")[0]
    age = re.search(r"年齡\s*[:：]\s*(\d+\s*歲(?:\s*\d+\s*個月)?|\d+\s*個月)", about)
    if age:
        rec["age"] = re.sub(r"\s+|^0歲(?=\s*\d)", "", age.group(1))
    rec["sex"] = SEX.get(field(about, "性別")[:1], rec["sex"])
    rec["breed"] = field(about, "品種") or rec["breed"]
    if field(about, "絕育狀態"):
        rec["neutered"] = field(about, "絕育狀態").startswith("已")
    rec["kind"] = "guinea_pig" if re.search(r"(?:天竺鼠|鼠鼠)性別", about) else cardlist.kinds.kind_of([rec["breed"], about[about.find("性別") - 4:]])
    note = re.search(r"其[他它]備註\s*[:：]\s*(.+)", about)
    if note:
        rec["note"] = note.group(1).strip(" =")[:140]
    return m.group(1)


def fetch(f):
    found = {}
    for home, page in HOMES:
        for n in range(1, 31):
            r = f.get(page.format(n=n), timeout=60)
            r.raise_for_status()
            found.update({k: v for k, v in list_cards(r.text, r.url, home).items() if k not in found})
            if f"/{n + 1}\"" not in r.text and f"/{n + 1}'" not in r.text:
                break
        EXTRA[home] = n
    recs, states, failed = [], collections.Counter(), 0
    for link, rec in found.items():
        try:
            r = f.get(link, timeout=40, retries=1)
            r.raise_for_status()
        except Exception:
            failed += 1  # not known whether it is offered: left out today
            continue
        state = add_page(rec, r.text)
        states[state or "not written"] += 1
        if state.startswith(OPEN) and not not_offered(rec["name"], rec["note"]):
            recs.append(rec)
    EXTRA.update({"listed": len(found), "states": dict(states.most_common()), "page_not_read": failed})
    if failed > len(found) * 0.3:
        raise RuntimeError(f"{failed} of {len(found)} pages were not read")
    if not recs:
        raise RuntimeError("no animals parsed")
    return recs
