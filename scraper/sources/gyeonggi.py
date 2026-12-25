"""Korea: 경기도 동물보호복지 플랫폼 (Gyeonggi Province animal welfare platform), dogs open for adoption requests.

The province's adoption centres (반려마루 여주, 반려마루 화성, 반려동물입양센터 수원) list their animals here.
The list is asked for dogs only (srchAnimalSe=D) whose adoption requests are open (srchSttus=1, 신청가능);
dogs whose requests are closed, confirmed or done are left out by the site itself.
Each card links to the dog's own page and shows its photo, name, sex and centre.
"""
import re

from scraper.common import cards, clean
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "경기도 동물보호복지 플랫폼（韓國 京畿道）"
URL = pick("https://animal.gg.go.kr/adoption-animals?srchAnimalSe=D&srchSttus=1&srchCnter=",
           "https://animal.gg.go.kr/adoption-animals?srchAnimalSe=C&srchSttus=1&srchCnter=",
           "https://animal.gg.go.kr/adoption-animals?srchAnimalSe=E&srchSttus=1&srchCnter=")
PAGE = URL + "&curPage={n}"
COMPLETE = True
EXTRA = {}
HREF = r"animal\.gg\.go\.kr/adoption-animals/\d+"


def read(html, base):
    out = []
    for c in cards(html, base, HREF).values():
        node = c.get("node")
        num = re.search(r"/adoption-animals/(\d+)", c["link"]).group(1)
        spans = [clean(s.get_text(" ")) for s in node.select(".subject span")] if node is not None else []
        centre = node.select_one(".name") if node is not None else None
        name = spans[0] if spans else cardlist.pick_name(c)
        f = cardlist.facts(" ".join(spans), spans)
        out.append({"id": f"kr-gg-{num}", "cc": "KR", "name": name[:60], "breed": "", "sex": f["sex"], "age": "",
                    "place": clean(centre.get_text(" ")) if centre is not None else "경기도",
                    "org": "경기도 반려동물 입양센터", "status": "listed", "photo": cardlist.photo_of(c, base),
                    "link": f"https://animal.gg.go.kr/adoption-animals/{num}", "note": "", "since": ""})  # the card holds only the name, the sex and the centre
    return out


def fetch(f):
    seen, recs, n, url = set(), [], 1, URL
    while url and n <= 30:
        r = f.get(url, timeout=60)
        r.raise_for_status()
        new = [x for x in read(r.text, r.url) if x["link"] not in seen]
        if not new:
            break
        for x in new:
            seen.add(x["link"])
            recs.append(x)
        n += 1
        url = PAGE.format(n=n)
    EXTRA["pages"] = n - 1
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
