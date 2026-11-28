"""Taiwan: Ministry of Agriculture open data 'animal adoption' (all public shelters, updated daily)."""
import base64
import collections
import re
from urllib.parse import quote

NAME = "農業部 動物認領養公開資料（全台公立收容所）"
URL = "https://data.gov.tw/dataset/85903"
API = "https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL"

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


def fetch(f):
    rows = []
    for page in range(60):
        r = f.get(f"{API}&$top=1000&$skip={page * 1000}", timeout=180)
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        if rows and batch[0] == rows[0]:
            break  # paging ignored by server
        rows.extend(batch)
        if len(batch) < 1000:
            break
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
        })
    return out
