"""Spain: Zaragoza city council open data, animals of the municipal animal protection centre (CMPA)
that are available for adoption (disponible == 1); dogs only (especie "Canina").

The data also holds the names and addresses of the people or police who brought an animal in; those fields are
never read. The text notes are not copied either (they can hold phone numbers).
"""
import datetime as dt
import re
from scraper.species import pick
from scraper.words import TODAY

NAME = "Centro Municipal de Protección Animal de Zaragoza（西班牙 薩拉戈薩 市政府開放資料）"
URL = "https://www.zaragoza.es/sede/portal/proteccion-animal/"
DATA_URL = "https://www.zaragoza.es/web/espacio-de-datos/servicio/catalogo/1300"
API = "https://www.zaragoza.es/sede/servicio/mascotas.json?q=disponible==1&rows=500&start={start}"
PAGE = "https://www.zaragoza.es/sede/servicio/mascotas/{id}"
COMPLETE = True
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both
SEX = {"macho": "公", "hembra": "母"}


def _age(born):
    try:
        b = dt.date.fromisoformat(born[:10])
        b = b.replace(year=b.year + 2000) if b.year < 100 else b  # some years are typed as 0013
    except Exception:
        return ""
    days = (dt.date.today() - b).days
    if days < 0:
        return ""
    return f"{days // 365}歲" if days >= 365 else f"{max(days // 30, 1)}個月"


def fetch(f):
    out, start, total = [], 0, None
    while total is None or start < total:
        r = f.get(API.format(start=start))
        r.raise_for_status()
        js = r.json()
        total = int(js.get("totalCount") or 0)
        rows = js.get("result") or []
        if not rows:
            break
        start += len(rows)
        for x in rows:
            if (x.get("especie") or "") != pick("Canina", "Felina") or str(x.get("disponible")) != "1":
                continue
            if any(TODAY.search(v) for v in x.values() if isinstance(v, str)):  # a remark such as "no está disponible para adopción"
                continue
            aid = str(x.get("id") or "")
            photo = x.get("foto") or ""
            if photo.startswith("//"):
                photo = "https:" + photo
            name = re.sub(r"\s*\([^)]*\)\s*$", "", (x.get("nombre") or "").strip()).strip()
            out.append({
                "id": f"es-zaragoza-{aid}",
                "cc": "ES",
                "name": (name or x.get("ficha") or aid).title()[:60],
                "breed": (x.get("raza") or "").strip().title(),
                "color": (x.get("color") or "").strip(),
                "sex": SEX.get((x.get("sexo") or "").strip().lower(), "未標示"),
                "age": _age(x.get("fechaNac") or ""),
                "neutered": x.get("esterilizado") if isinstance(x.get("esterilizado"), bool) else None,
                "intake": (x.get("fechaIngreso") or "")[:10],
                "place": "Zaragoza",
                "org": "Centro Municipal de Protección Animal de Zaragoza",
                "status": "available",
                "photo": photo,
                "link": PAGE.format(id=aid),
                "ref": x.get("ficha") or aid,
                "note": f"ficha {x.get('ficha') or aid}",
                "since": (x.get("fechaIngreso") or "")[:10],
            })
    EXTRA["total_animals"] = total
    if not out:
        raise RuntimeError("no dogs in the open data")
    return [{k: v for k, v in d.items() if v is not None} for d in out]
