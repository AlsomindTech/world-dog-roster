"""Reading pages that are not lists of cards: every animal stands under a heading, one after the other, or its facts stand
in a table or in lines such as "性別：メス". Small public offices often write their animals this way, with no page per animal.
"""
import re

from bs4 import BeautifulSoup, NavigableString, Tag
from bs4.element import PreformattedString

from scraper import ages
from scraper.common import clean, img_url

LEVEL = {f"h{i}": i for i in range(1, 7)}
FRAME = ("script", "style", "noscript", "template", "nav", "footer", "select")  # not "form": some offices' whole pages stand in one
NOT_ANIMAL = re.compile(r"(?:icon|logo|banner|btn|button|arrow|spacer|blank|pagetop|line_|facebook|twitter|instagram)[^/]*$|\.svg(?:\?|$)", re.I)


def parts(html_text, base, starts):
    """The animals of a page, in page order: [{"title", "under", "texts", "photos", "alts", "anchor"}].

    starts: a pattern that only the animals' headings fit. An animal's part runs to the next heading of the same or a higher
    level. "under": the headings above it ("犬" or "猫"); "anchor": the heading's id, so that a link can lead straight to it."""
    soup = BeautifulSoup(html_text, "lxml")
    for x in soup(FRAME):
        x.decompose()
    rx, out, cur, above = re.compile(starts), [], None, {}
    for el in soup.descendants:
        if isinstance(el, Tag):
            level = LEVEL.get(el.name)
            if level:
                text = clean(el.get_text(" "))
                above = {k: v for k, v in above.items() if k < level}
                if rx.search(text):
                    cur = {"title": text, "under": [above[k] for k in sorted(above)], "texts": [], "photos": [], "alts": [], "anchor": el.get("id") or "",
                           "level": level, "node": el}
                    out.append(cur)
                elif cur is not None and level <= cur["level"]:
                    cur = None
                above[level] = text
            elif el.name == "img" and cur is not None:
                src = img_url(el, base)
                if src and not NOT_ANIMAL.search(src.split("?")[0]) and src not in cur["photos"]:
                    cur["photos"].append(src)
                    cur["alts"].append(clean(el.get("alt")))
        elif cur is not None and isinstance(el, NavigableString) and not isinstance(el, PreformattedString):
            t = clean(el)
            if t and cur["node"] not in el.parents:
                cur["texts"].append(t)
    return out


# "🐾性格（好きな事・苦手な事）": the words about the animal come after it
ONLY_A_HEADING = re.compile(r"[^\w（(【\[]*[【\[]?(?:性格|特徴|紹介|コメント|備考|好きな事|苦手な事)(?:\s*[（(][^）)]*[）)])?[】\]]?\s*[:：▽▼]?")


def every_labelled(texts, labels):
    """{label: [value, ...]} from texts that follow each other: "性別：メス" in one, or "性別" and "メス" in two (a table, <b>性別</b>：メス)."""
    texts = list(texts)
    rx = re.compile(rf"({'|'.join(re.escape(x) for x in sorted(labels, key=len, reverse=True))})\s*(?:[:：▽▼]\s*(.*))?$", re.I | re.S)
    out = {}
    for i, x in enumerate(texts):
        m = rx.match(x)
        if not m:
            continue
        value, k = (m.group(2) or "").strip(), i + 1
        while (not value or ONLY_A_HEADING.fullmatch(value)) and k < len(texts) and k <= i + 3 and not rx.match(texts[k]):
            value, k = texts[k].lstrip(":： 　").strip(), k + 1
        out.setdefault(m.group(1).lower(), []).append(value)
    return out


def labelled(texts, labels):
    """{label: value}: the first value of every label that has one."""
    return {k: next((x for x in v if x), "") for k, v in every_labelled(texts, labels).items()}


FACTS_JA = {"breed": ("種類", "品種", "犬種", "猫種"), "sex": ("性別",), "age": ("推定年齢", "年齢", "年令", "生年月日", "推定生年月日"), "color": ("毛色", "被毛色"),
            "size": ("体格", "体の大きさ", "大きさ", "体型"), "note": ("センターからのコメント", "その他特徴", "性格", "特徴", "人馴れ", "人慣れ", "備考", "コメント", "紹介文"), "since": ("収容日", "収容年月日", "保護日", "入所日"),
            "updated": ("最終更新日", "更新日")}


# remarks that are the centre's own records, not words about the animal
NOT_ABOUT = re.compile(r"^[○〇■●◯・]|実施済|陰性|陽性|ワクチン|予防接種|検便|体重|現在の状態|時点での|発見されました|収容日|保護されました|マイクロチップ|^(?:種類|性別|年齢|体\s*格)\s*[:：]")


def facts_ja(html_text, today=None):
    """What the own page of an animal of a Japanese centre says in its table or lines, in the fields of a record; only what is there."""
    today = today or ages.today()
    soup = BeautifulSoup(html_text, "lxml")
    for x in soup(FRAME):
        x.decompose()
    said = every_labelled([clean(x) for x in soup.stripped_strings], [x for v in FACTS_JA.values() for x in v])
    # the same words can stand in the page's search fields: the first value that can be one is taken
    fits = {"breed": lambda x: len(x) <= 40 and x not in ("犬", "猫", "犬猫", "動物", "すべて", "全て", "その他"), "sex": lambda x: sex_ja(x) != "未標示" and len(x) <= 24, "age": lambda x: re.search(r"\d|[幼成老若高中]", x) and len(x) <= 40, "size": lambda x: x[0] in "小中大",
            "since": ages.day, "updated": ages.day, "note": lambda x: len(x) > 3 and not NOT_ABOUT.search(x) and not ONLY_A_HEADING.fullmatch(x)}
    got = {k: next((x for label in v for x in said.get(label, []) if x and fits.get(k, lambda x: len(x) <= 40)(x)), "") for k, v in FACTS_JA.items()}
    out = {}
    if got["breed"]:  # "種類：雑種 性別：メス 体 格：中型": all in one line
        out["breed"] = re.split(r"\s*(?:性別|体\s*格|毛色|年齢)\s*[:：]", got["breed"])[0]
    if got["sex"]:
        out["sex"] = sex_ja(got["sex"])
    if got["age"]:
        then = re.search(r"[（(]\s*(20\d\d)年?", ages.western(got["age"]))  # "2～4歳（2026年）": the year of the estimate
        age = re.sub(r"[（(].*$|\s*(?:体重|去勢|避妊|不妊|フィラリア|オス|メス).*$|^(?:推定)?生年月日\s*[:：]?\s*", "", got["age"]).strip()
        born = re.fullmatch(r"((?:19|20)\d\d)\s*[./年-]\s*(\d{1,2})\s*[./月-]\s*(\d{1,2})\s*日?\s*(?:頃|生まれ|生)?", ages.western(age))
        if born:  # "2017.9/26", "H30.7/12": the birthday stands in the place of the age
            age = "{}年{}月{}日".format(*born.groups())
        out["age"] = ages.since_then(age + ("歳" if re.fullmatch(r"\d{1,2}", age) else ""), then.group(1) if then else "", today)
    if got["color"]:
        out["color"] = got["color"]
    size = {"小": "S", "中": "M", "大": "L"}.get(got["size"][:1])
    if size:
        out["size"] = size
    if got["note"]:
        label = next((x for x in ("人馴れ", "人慣れ") if got["note"] in said.get(x, [])), "")  # "人馴れ：している" says nothing without its label
        out["note"] = ((label + "：" if label else "") + got["note"])[:100]
    for k in ("since", "updated"):
        if ages.day(got[k]):
            out[k] = ages.day(got[k])
    return out


def fill_ja(f, recs):
    """Opens every animal's own page and writes what it says into the fields that the list left empty. For short lists only.
    A field that says the same on every page is not about the animals (the page's search fields), and is not used.
    Returns how many pages did not open."""
    unread, found = 0, []
    for r in recs:
        try:
            g = f.get(r["link"], timeout=40, retries=1)
            if g.status_code != 200:
                raise OSError(g.status_code)
        except PermissionError:
            return len(recs)  # the site asks programs not to open these pages
        except Exception:
            unread += 1
            continue
        found.append((r, facts_ja(g.text)))
    for k in FACTS_JA:
        values = {x.get(k) for _, x in found}
        if len(found) >= 6 and len(values) == 1 and k != "breed":
            continue
        for r, x in found:
            if x.get(k) and (not r.get(k) or (k == "sex" and (r[k] == "未標示" or x[k].startswith(r[k])))):
                r[k] = x[k]
    return unread


def phone(html_text):
    """The first Japanese telephone number that the page gives after a word such as 電話 or 連絡先."""
    text = clean(BeautifulSoup(html_text, "lxml").get_text(" "))
    m = re.search(r"(?:電話(?:番号)?|TEL|☎|連絡先|問い?合わ?せ先)\s*[:：]?\s*(?:（[^）]{0,12}）)?\s*(0\d{1,4}[-－ー‐]\d{1,4}[-－ー‐]\d{3,4})", text, re.I)
    return re.sub(r"[－ー‐]", "-", m.group(1)) if m else ""


def sex_ja(text):
    """公 / 母 with （已結紮） where the text says it, from "雌（避妊済）", "オス 去勢済み", "不妊メス"."""
    m = re.search(r"メス|♀|雌|女の子|オス|♂|雄|男の子", text or "")
    if not m:
        return "未標示"
    sex = "母" if m.group(0) in ("メス", "♀", "雌", "女の子") else "公"
    done = re.search(r"(?<!未)(?:避妊|去勢|不妊)(?:去勢)?(?:手術)?\s*(?:済|有|あり|実施|メス|オス|雌|雄)", text)
    return sex + "（已結紮）" if done else sex
