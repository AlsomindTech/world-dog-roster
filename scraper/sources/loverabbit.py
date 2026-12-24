"""Taiwan: Taiwan Rabbit Saving Association (社團法人台灣愛兔協會), rabbits, guinea pigs and other small animals living in
its homes in Taipei and Kaohsiung.

The lists of the two homes are read; animals that found a home or died are moved by the association to lists of their
own (已成功送養, 天使的家), which are not read. A card that says 未開放領養 (not open yet) or 幼兔不送養 (too young) is left out.
"""
import re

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


def field(text, label):
    """The value of a line such as 兔兔品種 : 道奇兔 (also 鼠鼠性別, 其它備註)."""
    m = re.search(label + r"\s*[:：]\s*([^\s:：]+)", text)
    return m.group(1).strip("。；;,，") if m else ""


def parse(html_text, base, home):
    out, closed = [], 0
    for c in cards(html_text, base, HREF).values():
        text = clean(c.get("text"))
        title = cardlist.pick_name(c)
        if not title or not_offered(title, text) or re.search(r"送養狀態\s*[:：]\s*(?!開放|可|送養中)\S", text):
            closed += 1
            continue
        num = c["link"].rsplit("/", 1)[1]
        name = re.split(r"\s*[-－–(（]", title)[0].strip() or title
        neutered = field(text, "絕育狀態")
        rec = {"id": f"tw-loverabbit-{num}", "cc": "TW", "name": name[:60], "breed": field(text, "品種"),
               "sex": SEX.get(field(text, "性別")[:1], "未標示"), "age": "", "place": home, "org": "台灣愛兔協會",
               "status": "listed", "photo": cardlist.photo_of(c, base), "link": c["link"], "ref": num,
               "note": text[len(title):].replace(title, "").strip()[:100] if text.startswith(title) else text[:100]}
        if neutered:
            rec["neutered"] = neutered.startswith("已")
        rec["kind"] = cardlist.kinds.kind_of([field(text, "品種"), text], "", rec["breed"])
        out.append(rec)
    return out, closed


def fetch(f):
    recs, ids, closed = [], set(), 0
    for home, page in HOMES:
        for n in range(1, 31):
            r = f.get(page.format(n=n), timeout=60)
            r.raise_for_status()
            part, shut = parse(r.text, r.url, home)
            closed += shut
            new = [x for x in part if x["id"] not in ids]
            recs += new
            ids |= {x["id"] for x in new}
            if f"/{n + 1}\"" not in r.text and f"/{n + 1}'" not in r.text:
                break
        EXTRA[home] = n
    EXTRA["not_open"] = closed
    if not recs:
        raise RuntimeError("no animals parsed")
    return recs
