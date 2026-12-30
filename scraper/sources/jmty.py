"""Japan: Jimoty (jmty.jp) 'pet - dogs' rehoming board, all prefectures.

robots.txt allows all paths. About 50 listings per page; the run walks every page. Many owners leave the post standing when
the dog has found a home and only change its title; the title is read by scraper/titles.py. Posts about cats, birds and other
animals in this part of the board, and announcements of adoption days, are left out.
"""
import re

from scraper import titles
from scraper.common import cards

NAME = "ジモティー 犬の里親募集（日本全國）"
URL = "https://jmty.jp/all/pet-dog"
MAX_AGE_DAYS = 180  # posts older than this are not counted as valid
COMPLETE = True
EXTRA = {}
MAX_PAGES = 900

PREF = {
    "hokkaido": "北海道", "aomori": "青森県", "iwate": "岩手県", "miyagi": "宮城県", "akita": "秋田県",
    "yamagata": "山形県", "fukushima": "福島県", "ibaraki": "茨城県", "tochigi": "栃木県", "gunma": "群馬県",
    "saitama": "埼玉県", "chiba": "千葉県", "tokyo": "東京都", "kanagawa": "神奈川県", "niigata": "新潟県",
    "toyama": "富山県", "ishikawa": "石川県", "fukui": "福井県", "yamanashi": "山梨県", "nagano": "長野県",
    "gifu": "岐阜県", "shizuoka": "静岡県", "aichi": "愛知県", "mie": "三重県", "shiga": "滋賀県",
    "kyoto": "京都府", "osaka": "大阪府", "hyogo": "兵庫県", "nara": "奈良県", "wakayama": "和歌山県",
    "tottori": "鳥取県", "shimane": "島根県", "okayama": "岡山県", "hiroshima": "広島県", "yamaguchi": "山口県",
    "tokushima": "徳島県", "kagawa": "香川県", "ehime": "愛媛県", "kochi": "高知県", "fukuoka": "福岡県",
    "saga": "佐賀県", "nagasaki": "長崎県", "kumamoto": "熊本県", "oita": "大分県", "miyazaki": "宮崎県",
    "kagoshima": "鹿児島県", "okinawa": "沖縄県",
}
ART = r"^https://jmty\.jp/([a-z_]+)/pet-dog/article-([0-9a-z]+)/?$"
# the poster says the dog went to its new family: counted as adopted (only these exact phrases)
ADOPTED = re.compile(r"(里親(?:さん|様)?(?:が|も)?(?:決定|決まりました|決まりまし)|譲渡(?:先)?決定|譲渡済)")
CLOSED = re.compile(r"(決まりました|決定しました|募集終了|受付終了|締め切り|締切|成約|迷子|譲ってください|譲って下さい)")
CONFIRM_MAX = 100  # posts that left the list and are opened once a day to look for 里親決定 (3 s apart)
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
        adopted = bool(ADOPTED.search(title))
        if (CLOSED.search(title) and not adopted) or titles.not_one_dog(title):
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
            "org": "ジモティー", "status": "adopted" if adopted else ("reserved" if RESERVED.search(title) or titles.closed(title) else "listed"),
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


def confirm_adopted(f, gone):
    """Posts that left the list: open each once (at most CONFIRM_MAX a day) and return {id: proof} for those
    whose page title now says the dog found its family (里親決定 …). Anything else is not counted as adopted."""
    from bs4 import BeautifulSoup
    out = {}
    f.host_delay["jmty.jp"] = 3.0
    for r in gone[:CONFIRM_MAX]:
        try:
            g = f.get(r["link"], timeout=40, retries=1)
            if g.status_code != 200:
                continue
            soup = BeautifulSoup(g.text, "lxml")
            head = " ".join(x.get_text(" ") for x in soup.select("title, h1"))
            m = ADOPTED.search(head)
            if m:
                out[r["id"]] = f"ジモティー投稿標題：{m.group(1)}"
        except Exception:
            continue
    return out
