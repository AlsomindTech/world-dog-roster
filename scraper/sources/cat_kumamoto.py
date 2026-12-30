"""Japan: Kumamoto Prefecture (熊本県動物愛護), dogs and cats that can be adopted from its health centres and animal centre.

The cards have no name; the animal's own page often gives one in a remark ("呼称：裕二郎"). Without it the name is the kind and the
control number. (Kumamoto City has a centre and a list of its own: kumamoto_city.py.)
"""
import re

from scraper import headings
from scraper.sources import cardlist
from scraper.species import pick

NAME = "熊本県動物愛護（日本 熊本縣）"
URL = "https://www.kumamoto-doubutuaigo.jp/animals/index/type_id:2/animal_id:" + pick("1", "2")
COMPLETE = True
EXTRA = {}
HREF = r"/animals/detail/\d+$"
PAGE = URL + "/page:{n}"
CALLED = re.compile(r"(?:(?:保健所|センター)(?:での|の)?)?(?:呼称|呼び名|名前|愛称|仮名|通称)\s*(?:は|[:：])\s*「?([^\s「」。、，,（(♪☆★]{1,20})」?(?:です)?")
WITH_AGE = re.compile(r"^\s*([^\s\d０-９。、]{1,10}?(?:君|くん|ちゃん|さん))\s*([0-9０-９]{1,2})\s*[歳才]\s*$")  # "ソラ君９歳": its name and its real age


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=60, cc="JP", org="熊本県動物愛護センター・保健所", place="熊本県", idp="jp-kumamoto", all_dogs=True)
    for r in recs:
        kind = re.search(r"種類\s*(\S+)", r["note"])
        ref = re.search(r"個体管理ナンバー\s*([A-Z0-9-]+)", r["note"])
        place = re.search(r"保健所\s+(\S+(?:保健所|センター))", r["note"])
        came = re.search(r"収容日\s*(20\d\d)年(\d{1,2})月(\d{1,2})日", r["note"])
        r["breed"] = kind.group(1) if kind else ""
        r["ref"] = ref.group(1) if ref else ""
        r["name"] = " ".join(x for x in (r["breed"], r["ref"]) if x) or pick("犬", "猫")
        r["name_placeholder"] = True
        if place:
            r["place"] = f"熊本県 {place.group(1)}"
        if came:
            r["since"] = f"{came.group(1)}-{int(came.group(2)):02d}-{int(came.group(3)):02d}"
        r["note"] = ""  # the rest of the card is the centre's phone number
    EXTRA.update(pages=pages, own_pages_not_read=headings.fill_ja(f, recs))
    for r in recs:
        said = CALLED.search(r["note"])
        both = WITH_AGE.match(r["note"])
        if both:
            r.update(name=both.group(1), age=f"{int(both.group(2))}歲", note="")
            r.pop("name_placeholder", None)
        elif said:
            r["name"] = said.group(1)[:40]
            r.pop("name_placeholder")
            r["note"] = (r["note"][:said.start()] + r["note"][said.end():]).strip(" 　、。")
    if not recs:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
