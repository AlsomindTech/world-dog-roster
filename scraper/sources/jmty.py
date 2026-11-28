"""Japan: Jimoty (jmty.jp) 'pet - dogs' rehoming board, all prefectures.

robots.txt allows all paths. About 50 listings per page; the run walks every page.
"""
import re

from scraper.common import cards

NAME = "ジモティー 犬の里親募集（日本全國）"
URL = "https://jmty.jp/all/pet-dog"
MAX_AGE_DAYS = 180  # posts older than this are not counted as valid
COMPLETE = True
EXTRA = {}
MAX_PAGES = 900

PREF = {
    "hokkaido": "北海道", "aomori": "青森縣", "iwate": "岩手縣", "miyagi": "宮城縣", "akita": "秋田縣",
    "yamagata": "山形縣", "fukushima": "福島縣", "ibaraki": "茨城縣", "tochigi": "栃木縣", "gunma": "群馬縣",
    "saitama": "埼玉縣", "chiba": "千葉縣", "tokyo": "東京都", "kanagawa": "神奈川縣", "niigata": "新潟縣",
    "toyama": "富山縣", "ishikawa": "石川縣", "fukui": "福井縣", "yamanashi": "山梨縣", "nagano": "長野縣",
    "gifu": "岐阜縣", "shizuoka": "靜岡縣", "aichi": "愛知縣", "mie": "三重縣", "shiga": "滋賀縣",
    "kyoto": "京都府", "osaka": "大阪府", "hyogo": "兵庫縣", "nara": "奈良縣", "wakayama": "和歌山縣",
    "tottori": "鳥取縣", "shimane": "島根縣", "okayama": "岡山縣", "hiroshima": "廣島縣", "yamaguchi": "山口縣",
    "tokushima": "德島縣", "kagawa": "香川縣", "ehime": "愛媛縣", "kochi": "高知縣", "fukuoka": "福岡縣",
    "saga": "佐賀縣", "nagasaki": "長崎縣", "kumamoto": "熊本縣", "oita": "大分縣", "miyazaki": "宮崎縣",
    "kagoshima": "鹿兒島縣", "okinawa": "沖繩縣",
}
ART = r"^https://jmty\.jp/([a-z_]+)/pet-dog/article-([0-9a-z]+)/?$"
CLOSED = re.compile(r"(里親決定|決まりました|決定しました|募集終了|受付終了|締め切り|締切|成約|迷子|譲ってください|譲って下さい)")
RESERVED = re.compile(r"(候補|お見合い|交渉中|予約|商談中|仮決定|トライアル)")
SEX = {"オス": "公", "メス": "母"}


def page_url(n):
    return URL if n == 1 else f"{URL}/p-{n}"


def _age(t):
    t = t.replace("才", "歲").replace("ヶ月", "個月")
    return t


def parse(html_text, base, today=None):
    import datetime as dt
    today = today or dt.date.today()
    out = []
    for link, c in cards(html_text, base, ART).items():
        m = re.match(ART, link)
        title = c["title"] or c["text"][:60]
        if CLOSED.search(title):
            continue
        photo = c["img"] if c["img"] and "no_img" not in c["img"] and "/articles/images/" in c["img"] else ""
        txt = c["text"]
        ms = list(re.finditer(r"(オス|メス|性別不明)\s*((?:\d+才)?(?:\d+ヶ月)?)", txt))
        sm = next((x for x in ms if x.group(2)), ms[0] if ms else None)
        sex = SEX.get(sm.group(1), "未標示") if sm else "未標示"
        age = _age(sm.group(2)) if sm and sm.group(2) else ""
        breed, city = "", ""
        node = c["node"]
        if node is not None:
            for a in node.find_all("a", href=True):
                h = a["href"]
                t = " ".join(a.get_text(" ").split())
                if re.search(r"/all/pet-dog/g-\d+", h) and t not in ("その他", "犬"):
                    breed = t
                elif re.search(r"/pet-dog/g-[a-z0-9]+/a-\d+", h) and not city:
                    city = t
        since = ""
        dm = re.search(r"作成\s*(\d{1,2})月(\d{1,2})日", txt)
        if dm:
            mo, d = int(dm.group(1)), int(dm.group(2))
            y = today.year if (mo, d) <= (today.month, today.day) else today.year - 1
            since = f"{y:04d}-{mo:02d}-{d:02d}"
        pref = PREF.get(m.group(1), "")
        out.append({
            "id": f"jp-jmty-{m.group(2)}", "cc": "JP", "name": title[:80], "breed": breed, "sex": sex,
            "age": age, "place": f"{pref}{city}" if city and pref else (pref or city),
            "org": "ジモティー（個人或團體刊登）", "status": "reserved" if RESERVED.search(title) else "listed",
            "photo": photo, "link": link, "note": "", "since": since,
        })
    return out


def fetch(f):
    global COMPLETE
    COMPLETE = True
    EXTRA.clear()
    f.host_delay["jmty.jp"] = 3.0  # the site asks crawlers for at least 2 s between requests
    recs, seen, empty_run = [], set(), 0
    last = 0
    for n in range(1, MAX_PAGES + 1):
        r = f.get(page_url(n), timeout=60)
        if r.status_code == 404:
            break
        r.raise_for_status()
        got = [x for x in parse(r.text, r.url) if x["id"] not in seen]
        last = n
        if not got:
            empty_run += 1
            if empty_run >= 2:
                break
            continue
        empty_run = 0
        for x in got:
            seen.add(x["id"])
            recs.append(x)
    EXTRA["pages"] = last
    if last >= MAX_PAGES:
        COMPLETE = False
    if not recs:
        raise RuntimeError("no listings parsed")
    return recs
