"""Taiwan: Ministry of Agriculture open data 'animal adoption' (all public shelters, updated daily)."""
NAME = "農業部 動物認領養公開資料（全台公立收容所）"
URL = "https://data.gov.tw/dataset/85903"
API = "https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL"

SEX = {"M": "公", "F": "母"}
AGE = {"CHILD": "幼犬", "ADULT": "成犬"}
SIZE = {"SMALL": "小型", "MEDIUM": "中型", "BIG": "大型"}
STATUS = {"OPEN": "available", "ADOPTED": "adopted"}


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
            "link": "https://www.pet.gov.tw/AnimalApp/AnnounceMent.aspx?PageType=Adopt",
            "link_kind": "shelter",  # no page per dog: ask the shelter with ref and contact
            "ref": subid,
            "contact": " ".join(x for x in ((x.get("shelter_name") or "").strip(), (x.get("shelter_tel") or "").strip(),
                                            addr) if x),
            "note": note,
            "since": "" if (x.get("animal_opendate") or "").startswith("1900") else (x.get("animal_opendate") or "")[:10],
        })
    return out
