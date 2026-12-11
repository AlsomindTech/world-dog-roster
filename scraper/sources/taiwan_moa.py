"""Taiwan: Ministry of Agriculture open data 'animal adoption' (all public shelters, updated daily).

Since 2026-12-10 data.moa.gov.tw does not answer computers outside Taiwan (the GitHub runner, in the US, gets no
answer; from Taiwan it works). So a computer in Taiwan downloads the same open data every day and sends the file,
unchanged, to the tw-feed branch (scraper/tw_feed_upload.py). The daily run reads the ministry's site first; when
the site does not answer, it reads that file, but only if it was downloaded in the last FEED_MAX_HOURS hours.
"""
import base64
import collections
import datetime as dt
import gzip
import json
import os
import re
from urllib.parse import quote

NAME = "農業部 動物認領養公開資料（全台公立收容所）"
URL = "https://data.gov.tw/dataset/85903"
API = "https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL"
FEED = os.environ.get("TW_FEED", "tw-feed.json.gz")  # the workflow puts the tw-feed file here
FEED_MAX_HOURS = 30  # same limit as the web page: older data is not used
EXTRA = {}
MAX_UPDATE_AGE_DAYS = 365  # a dog whose record (data or photo) has not changed for a year is not shown

SEX = {"M": "公", "F": "母"}
AGE = {"CHILD": "幼犬", "ADULT": "成犬"}
SIZE = {"SMALL": "小型", "MEDIUM": "中型", "BIG": "大型"}
STATUS = {"OPEN": "available", "ADOPTED": "adopted"}

# Each dog has its own page on pet.gov.tw. The address needs the dog's shelter number (收容編號) and the
# shelter's code. Most shelter numbers start with that code (e.g. RAAAG1080527002); for shelters whose numbers
# do not, the code comes from this list, copied from the shelter menu on pet.gov.tw.
SHELTER_CODE = {
    "新北市政府動物保護防疫處": "AAAAG", "新北市新店區公立動物之家": "AAACG", "新北市板橋區公立動物之家": "AAADG",
    "新北市中和區公立動物之家": "AAAEG", "新北市淡水區公立動物之家": "AAAFG", "新北市瑞芳區公立動物之家": "AAAGG",
    "新北市五股區公立動物之家": "AAAHG", "新北市八里區公立動物之家": "AAAIG", "新北市三芝區公立動物之家": "AAAJG",
    "宜蘭縣流浪動物中途之家": "BAAAG", "桃園市動物保護教育園區": "CAAAG", "新竹縣動物保護教育園區": "DAAAG",
    "苗栗縣動物保護教育園區": "EAAAG", "臺中市動物之家南屯園區": "FAAAG", "臺中市動物之家后里園區": "FAABG",
    "彰化縣流浪狗中途之家臨時收容所": "GAAAG", "南投縣公立動物收容所": "HAAAG", "雲林縣流浪動物收容所": "IAAAG",
    "嘉義縣動物保護教育園區": "JAAAG", "高雄市壽山動物保護教育園區": "LAAAG", "高雄市燕巢動物保護關愛園區": "LAABG",
    "屏東縣公立犬貓中途之家": "MAAAG", "屏東縣動物之家": "MAABG", "臺東縣動物收容中心": "NAAAG",
    "花蓮縣狗貓躍動園區": "OAAAG", "澎湖縣流浪動物收容中心": "PAAAG", "基隆市寵物銀行": "QAAAG",
    "新竹市動物保護教育園區": "RAAAG", "嘉義市動物保護教育園區": "TAAAG", "臺南市動物之家灣裡站": "UAAAG",
    "臺南市動物之家善化站": "UAABG", "臺南市學甲多功能教育園區": "UAACG", "臺北市動物之家": "VAAAG",
    "連江縣動物之家": "XAAAG", "金門縣動物收容中心": "YAAAG",
}
CODE_IN_NUMBER = re.compile(r"([A-Z]{4}G)(?=\d)")
GENERAL = "https://www.pet.gov.tw/AnimalApp/AnnounceMent.aspx?PageType=Adopt"


# ---- personal data: the repository is public, so phone numbers, people's names and house numbers are removed here ----
PHONE = re.compile(r"(?:\+?886[-\s]?|0)(?:9\d{2}[-\s]?\d{3}[-\s]?\d{3}|\d{1,2}[-\s)）]?\d{3,4}[-\s]?\d{3,4})(?:\s*(?:分機|#|ext\.?)\s*\d+)?")
HOUSE = re.compile(r"\d+\s*(?:鄰|巷|弄|號|樓|之)|[一二三四五六七八九十百]+\s*(?:鄰|號|樓)")
PLACE = re.compile(r"[縣區鄉鎮市村里路街道段]|(?:附近|路邊|路旁|公園|車站|學校|國小|國中|市場|夜市|停車場|交流道|捷運|社區|部落|大樓|工業區|山區|海邊|河堤)"
                   r"|[頂坪埔坑崙厝寮橋港溪河湖廟宮寺站口邊旁]$")  # a place word, or ending like a place name
NAME_IN_TEXT = re.compile(r"(?:我叫|牠叫|他叫|她叫|名字叫|名字是|叫做)\s*[「『\"']?([\u4e00-\u9fffA-Za-z]{1,5}?)[」』\"']?(?=[，,。！!~～、\s]|$)")
NOT_NAMES = {"一隻", "狗狗", "大家", "毛孩", "浪浪", "妹妹", "弟弟", "男生", "女生", "公的", "母的", "小狗", "這隻"}


def found_place(text):
    """Where the dog was found, kept to the road or area: no house numbers, names or phone numbers."""
    text = PHONE.sub(" ", text or "")
    for part in re.split(r"[，,、;；/\s]+", text):
        m = HOUSE.search(part)
        part = (part[:m.start()] if m else part).strip(" -－:：()（）")
        if part and PLACE.search(part):  # the first piece that names a place; other pieces may be people
            return part
    return ""


def story_text(*parts):
    """The shelter's own description, as written, without phone numbers."""
    out = []
    for t in parts:
        t = PHONE.sub("（電話已移除）", re.sub(r"\s+", " ", t or "")).strip()
        if t and t not in out and t not in ("無", "-", "N/A"):
            out.append(t)
    return "\n".join(out)


def name_in(story):
    m = NAME_IN_TEXT.search(story or "")
    return m.group(1) if m and m.group(1) not in NOT_NAMES and not m.group(1).startswith("一") else ""


def _b64(text):
    return quote(base64.b64encode(text.encode()).decode(), safe="")


def dog_page(subid, shelter, learned):
    """The dog's own page, or None when the shelter's code is unknown."""
    if not subid:
        return None
    m = CODE_IN_NUMBER.match(subid)
    code = m.group(1) if m else SHELTER_CODE.get(shelter) or learned.get(shelter)
    if not code:
        return None
    return f"https://www.pet.gov.tw/AnimalApp/AnnounceSingle.aspx?PageType=Adopt&AcNum={_b64(subid)}&UT={_b64(code)}"


def rows_from_site(f):
    rows = []
    for page in range(60):
        # 20 s to connect (the site gives no answer at all to computers outside Taiwan), 180 s to read
        r = f.get(f"{API}&$top=1000&$skip={page * 1000}", timeout=(20, 180), retries=1)
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        if rows and batch[0] == rows[0]:
            break  # paging ignored by server
        rows.extend(batch)
        if len(batch) < 1000:
            break
    return rows


def rows_from_feed():
    """The same open data, downloaded in Taiwan and sent to the tw-feed branch; only a recent download is used."""
    if not os.path.exists(FEED):
        raise RuntimeError("no file from Taiwan (tw-feed branch)")
    with gzip.open(FEED, "rt", encoding="utf-8") as fh:
        d = json.load(fh)
    got = dt.datetime.fromisoformat(d["downloaded_at"])
    hours = (dt.datetime.now(dt.timezone.utc) - got).total_seconds() / 3600
    if hours > FEED_MAX_HOURS:
        raise RuntimeError(f"the file from Taiwan was downloaded {hours:.0f} hours ago (limit {FEED_MAX_HOURS})")
    rows = d.get("rows") or []
    if d.get("source") != API or not isinstance(rows, list) or not rows or not all(isinstance(x, dict) for x in rows):
        raise RuntimeError("the file from Taiwan is not the ministry's animal adoption data")
    EXTRA["downloaded_in_taiwan_at"] = d["downloaded_at"]
    return rows


def fetch(f):
    try:
        rows = rows_from_site(f)
        EXTRA["read_from"] = "data.moa.gov.tw"
    except Exception as e:  # the site did not answer or gave an error: use the copy downloaded in Taiwan
        EXTRA["site_error"] = f"{type(e).__name__}: {str(e)[:120]}"
        rows = rows_from_feed()
        EXTRA["read_from"] = "tw-feed (downloaded in Taiwan)"
    # shelters not in the list above: learn their code from their other dogs' numbers
    seen = collections.defaultdict(collections.Counter)
    for x in rows:
        m = CODE_IN_NUMBER.match((x.get("animal_subid") or "").strip())
        if m:
            seen[(x.get("shelter_name") or "").strip()][m.group(1)] += 1
    learned = {k: v.most_common(1)[0][0] for k, v in seen.items()}
    out = []
    for x in rows:
        if x.get("animal_kind") != "狗":
            continue
        status = STATUS.get(x.get("animal_status"))
        if not status:
            continue
        # no open date = 待認領 on pet.gov.tw (waiting for the owner, not open for adoption): not listed.
        # Known gap: dogs shown as ※已出所 on pet.gov.tw can still be OPEN here, and pet.gov.tw does not allow
        # crawlers (robots.txt), so they cannot be checked there.
        if status == "available" and not (x.get("animal_opendate") or "").strip():
            continue
        photo = (x.get("album_file") or "").strip()
        if photo.startswith("http://"):
            photo = "https://" + photo[len("http://"):]
        addr = (x.get("shelter_address") or "").strip()
        city = addr[:3] if len(addr) >= 3 else ""
        variety = (x.get("animal_Variety") or "").strip() or "未標示"
        colour = (x.get("animal_colour") or "").strip()
        subid = (x.get("animal_subid") or "").strip()
        bits = [SIZE.get(x.get("animal_bodytype"), ""), "已結紮" if x.get("animal_sterilization") == "T" else ""]
        note = "｜".join(b for b in bits if b)
        page = dog_page(subid, (x.get("shelter_name") or "").strip(), learned)
        story = story_text(x.get("animal_remark"), x.get("animal_caption"))
        intake = (x.get("animal_createtime") or "").strip().replace("/", "-")[:10]
        changed = [d for d in ((x.get(k) or "").strip().replace("/", "-")[:10] for k in ("animal_update", "album_update"))
                   if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
        out.append({
            "id": f"tw-{x.get('animal_id')}",
            "cc": "TW",
            "name": f"{colour}{variety}".strip() or "未命名",
            "color": colour,  # as the source writes it
            "size": {"SMALL": "S", "MEDIUM": "M", "BIG": "L"}.get(x.get("animal_bodytype"), ""),
            "neutered": {"T": True, "F": False}.get(x.get("animal_sterilization")),
            "breed": variety,
            "sex": SEX.get(x.get("animal_sex"), "未標示"),
            "age": AGE.get(x.get("animal_age"), "未標示"),
            "place": city,
            "org": (x.get("shelter_name") or x.get("animal_place") or "").strip(),
            "status": status,
            "photo": photo,
            "link": page or GENERAL,
            "link_kind": "page" if page else "shelter",  # shelter: no page found for this dog; ask with ref
            "ref": subid,
            "contact": " ".join(x for x in ((x.get("shelter_name") or "").strip(), (x.get("shelter_tel") or "").strip(),
                                            addr) if x),
            "note": note,
            "since": "" if (x.get("animal_opendate") or "").startswith("1900") else (x.get("animal_opendate") or "")[:10],
            "updated": max(changed) if changed else "",  # last change of the record (animal_update / album_update)
            "intake": intake if re.fullmatch(r"\d{4}-\d{2}-\d{2}", intake) else "",  # = 入所日期 on pet.gov.tw
            "found": found_place(x.get("animal_foundplace")),
            "story": story,  # open government data: attribute the Ministry of Agriculture when shown
            "name_placeholder": True,  # the source has no name field: name is colour + breed
            "name_text": name_in(story),
        })
    return out
