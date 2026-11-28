"""Europe: TailHarbor, an index of ~2,900 shelters in ~40 European countries.

Read only through its public image sitemap (allowed in robots.txt), which lists every animal
that has a photo, with name, breed text, sex, shelter, city and the stored photo.
The sitemap has dogs, cats and small animals together, so each entry is classified here.
"""
import html
import re
from collections import defaultdict

from scraper.common import clean
from scraper.countries import NAME_TO_CC

NAME = "TailHarbor（歐洲約 40 國、近 3,000 家收容所彙整）"
URL = "https://tailharbor.eu/"
INDEX = "https://tailharbor.eu/sitemap-images"
COMPLETE = True
EXTRA = {}

URL_RE = re.compile(r"<url>(.*?)</url>", re.S)
CAP_RE = re.compile(r"^(.*?),\s*(.*?)\s+available for adoption at\s+(.*)\s+in\s+(.*)$", re.S)

CAT_RE = re.compile(
    r"\b(cats?|kittens?|domestic (short|medium|long)\s?hair\w*|european shorthair|europ[aä]isch\w*|europ[eé]en|"
    r"british (short|long)hair|british blue|maine coon|persian|perser|siamese|siam|ragdoll|bengal|sphynx|"
    r"norwegian forest|norwegische waldkatze|siberian cat|sibirische katze|russian blue|russisch blau|abyssinian|"
    r"scottish fold|birman|heilige birma|exotic shorthair|devon rex|cornish rex|selkirk rex|oriental \w+|burmese|"
    r"tonkinese|turkish angora|turkish van|chartreux|kart[aä]user|savannah|manx|bombay|himalayan|somali|"
    r"egyptian mau|ocicat|balinese|havana brown|havana|korat|nebelung|ragamuffin|american shorthair|snowshoe|tabby|"
    r"calico|tortoiseshell|tortie|hauskatze|katze|kater|kurzhaar|langhaar|shorthair|longhair|gat[oa]s?|gatt[oa]|"
    r"gatti|chat|chatte|chaton|kot|koty|ma[cč]ka|macska|pisica|kissa|katt|kat)\b", re.I)
OTHER_RE = re.compile(
    r"\b(rabbits?|bunn(y|ies)|lapins?|kaninchen|konijn\w*|conej\w+|conigli\w*|kr[oó]li\w*|kralik\w*|ny[uú]l|lionhead|"
    r"l[oö]wenkopf|widder\w*|zwergkaninchen|farbenzwerg|hasen?|guinea pigs?|meerschweinchen|cavia|cobayes?|cobayas?|"
    r"cochons? d.inde|porcellin\w+|swink\w+|hamsters?|gerbils?|degus?|chinchillas?|ferrets?|frettchen|furets?|"
    r"hur[oó]n|ratte|ratten|rats?|mouse|m[aä]use|maus|mice|small.furry|smallfurry|rodents?|nager|birds?|v[oö]gel|"
    r"oiseaux?|parrots?|papageien?|budgies?|wellensittich\w*|nymphensittich\w*|sittich\w*|cockatiels?|canar(y|ies)|"
    r"kanarien\w*|perruches?|pigeons?|tauben?|chickens?|h[uü]hner|huhn|hens?|ducks?|enten?|geese|goose|g[aä]nse|"
    r"tortoises?|turtles?|schildkr\w+|reptiles?|snakes?|schlangen?|lizards?|geckos?|horses?|pferde?|ponys?|"
    r"ponies|donkeys?|esel|goats?|ziegen?|sheep|schafe?|pigs?|schweine?|minipigs?|cows?)\b", re.I)
DOG_BREEDISH = re.compile(r"\b(terrier|retriever|tolling|toller|rat terrier)\b", re.I)
SHELTER_CAT = re.compile(
    r"(katz|kitt|felin|gatt|gatos|gatit|pisic|mačk|macsk|kočk|kocour|kissa|kattens|katte\b|katten\b|"
    r"\bcats?\b|\bchats?\b|chaton|cat'|\bkot\b|\bkoty\b|\bkat\b|miau|meow|purr|feline)", re.I)
SHELTER_DOG = re.compile(
    r"(hund|\bdogs?\b|dog\b|chien|perr[oa]|\bcan[ei]\b|\bcani\b|c[aâ]ine|c[aă]tel|\bpies|\bpsy\b|ps[oó]w|kutya|"
    r"\bpes\b|koir|\bhond|galgo|podenc|greyhound|lurcher|husky|collie|terrier|spaniel|retriever|shepherd|bulldog|"
    r"pointer|setter|\bhound|canin|canil|perrer|c[aã]es|c[aã]o\b|schronisko dla ps)", re.I)
DOG_SLUG_WORDS = (
    "terrier", "spaniel", "retriever", "shepherd", "schaefer", "schäfer", "pastor", "berger", "collie", "husky",
    "malinois", "podenco", "galgo", "greyhound", "lurcher", "whippet", "beagle", "bulldog", "bully", "mastiff",
    "dogue", "dogo", "corso", "boxer", "pinscher", "dobermann", "doberman", "rottweiler", "hovawart", "labrador",
    "setter", "pointer", "bracke", "hound", "dackel", "dachshund", "chihuahua", "spitz", "pudel", "poodle",
    "schnauzer", "jack-russell", "staff", "pitbull", "pit-bull", "akita", "shiba", "malamute", "sennen",
    "molosser", "kangal", "herder", "corgi", "pyren", "laika", "hund", "dog", "caine", "catel", "perro", "chien",
    "pies", "kutya",
)
COUNTRY_SLUG = {
    "DE": "germany", "FR": "france", "PL": "poland", "ES": "spain", "GB": "united-kingdom", "UA": "ukraine",
    "IT": "italy", "NL": "netherlands", "PT": "portugal", "CZ": "czech-republic", "HU": "hungary", "GR": "greece",
    "CH": "switzerland", "RO": "romania", "BE": "belgium", "BY": "belarus", "AT": "austria", "SK": "slovakia",
    "SE": "sweden", "BA": "bosnia-and-herzegovina", "EE": "estonia", "LT": "lithuania", "BG": "bulgaria",
    "HR": "croatia", "CY": "cyprus", "IE": "ireland", "SI": "slovenia", "RS": "serbia", "LV": "latvia",
    "FI": "finland", "DK": "denmark", "TR": "turkey", "NO": "norway", "MK": "north-macedonia", "AL": "albania",
    "ME": "montenegro", "LU": "luxembourg", "MT": "malta", "XK": "kosovo",
}


def _tag(block, name):
    m = re.search(rf"<{name}>(.*?)</{name}>", block, re.S)
    if not m:
        return ""
    v = m.group(1).strip()
    if v.startswith("<![CDATA[") and v.endswith("]]>"):
        v = v[9:-3]
    return clean(html.unescape(v))


def parse_part(text):
    """Return raw entries from one image-sitemap part."""
    out = []
    for block in URL_RE.findall(text):
        loc = _tag(block, "loc")
        img = _tag(block, "image:loc")
        if not loc or not img or "/animals/" not in loc:
            continue
        out.append({"loc": loc, "img": img, "title": _tag(block, "image:title"),
                    "cap": _tag(block, "image:caption"), "geo": _tag(block, "image:geo_location")})
    return out


def _has(text, words):
    t = f" {text} "
    return any(w in t for w in words)


def describe(e):
    """Turn one raw entry into fields plus a kind hint: dog / cat / other / amb (unclear)."""
    title = e["title"]
    if title.lower().endswith(" for adoption"):
        title = title[: -len(" for adoption")]
    name, sep, breed_txt = title.rpartition(" - ")
    if not sep:
        name, breed_txt = title, ""
    m = CAP_RE.match(e["cap"])
    mid, shelter, city = (m.group(2), m.group(3), m.group(4)) if m else ("", "", "")
    sex = ""
    sm = re.search(r"\b(male|female)\b", mid)
    if sm:
        sex = "公" if sm.group(1) == "male" else "母"
    # path: .../animals/<cc>/<shelter-key>/<animal-key>/c-<hash>.webp
    pm = re.search(r"/animals/([a-z]{2})/([^/]+)/(.+)/[^/]+$", e["img"])
    cc = shelter_key = animal_key = ""
    if pm:
        cc, shelter_key, animal_key = pm.group(1).upper(), pm.group(2), pm.group(3)
    geo = e["geo"]
    if not cc and geo:
        cc = NAME_TO_CC.get(geo.split(",")[-1].strip().lower(), "")
    if cc == "UK":
        cc = "GB"
    slug = e["loc"].rstrip("/").rsplit("/", 1)[-1]
    b = breed_txt.lower()
    # name part of the slug is dropped so a dog called 'Kitty' or 'Bunny' is not misread
    name_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    rest = slug[len(name_slug):] if name_slug and slug.startswith(name_slug) else slug
    slug_words = rest.replace("-", " ")
    unmapped = breed_txt == "mixed breed"  # lower case: shelter's own breed text was not recognised
    generic = "mixed breed" in b or not b
    if not DOG_BREEDISH.search(b) and (OTHER_RE.search(b) or (generic and OTHER_RE.search(slug_words))):
        kind = "other"
    elif CAT_RE.search(b) or (unmapped and CAT_RE.search(slug_words)):
        kind = "cat"
    elif generic:
        kind = "dog" if (unmapped and _has(slug_words, DOG_SLUG_WORDS)) else "amb"
    else:
        kind = "dog"
    # breed shown to people: drop colour words in front of 'Mixed Breed'
    shown = breed_txt
    if "mixed breed" in b:
        shown = "混種"
    skip = (geo.split(",")[-1].strip().lower(), shelter.lower())
    place = city if city and city.lower() not in skip else ""
    if not place and "," in geo and geo.split(",")[0].strip().lower() not in skip:
        place = geo.split(",")[0].strip()
    key = re.sub(r"[^A-Za-z0-9_.:-]+", "_", f"{shelter_key}:{animal_key}" if shelter_key else slug)
    photo = e["img"]
    thumb = re.sub(r"(\.webp|\.jpe?g|\.png)$", r"-thumb\1", photo) if re.search(r"/c-[0-9a-f]+\.(webp|jpe?g|png)$", photo) else ""
    return {
        "kind": kind, "shelter_key": shelter_key, "shelter": shelter,
        "rec": {
            "id": f"th-{key}", "cc": cc, "name": name.strip() or "未命名", "breed": shown, "sex": sex or "未標示",
            "age": "", "place": place, "org": shelter, "status": "listed", "photo": photo, "thumb": thumb,
            "link": e["loc"], "note": "",
        },
    }


def classify(items):
    """Decide unclear entries by looking at the rest of the same shelter."""
    by_shelter = defaultdict(lambda: {"dog": 0, "cat": 0, "other": 0, "amb": 0, "name": ""})
    for it in items:
        s = by_shelter[it["shelter_key"]]
        s[it["kind"]] += 1
        s["name"] = it["shelter"] or s["name"]
    stats = {"dog": 0, "cat": 0, "other": 0, "amb_dog": 0, "amb_cat": 0}
    out = []
    for it in items:
        k = it["kind"]
        if k == "amb":
            s = by_shelter[it["shelter_key"]]
            nm = s["name"]
            cat_name, dog_name = bool(SHELTER_CAT.search(nm)), bool(SHELTER_DOG.search(nm))
            if cat_name and not dog_name:
                k = "cat"
            elif dog_name and not cat_name:
                k = "dog"
            elif s["cat"] + s["other"] > 0 and s["dog"] == 0:
                k = "cat"
            else:
                k = "dog"
            stats["amb_" + ("dog" if k == "dog" else "cat")] += 1
        else:
            stats[k] += 1
        if k == "dog":
            out.append(it["rec"])
    return out, stats


def fetch(f):
    global COMPLETE
    COMPLETE = True
    EXTRA.clear()
    r = f.get(INDEX, timeout=120)
    r.raise_for_status()
    parts = [html.unescape(u) for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", r.text)]
    if not parts:
        raise RuntimeError("image sitemap index has no parts")
    entries, failed = [], []
    for u in parts:
        try:
            pr = f.get(u, timeout=300)
            pr.raise_for_status()
            got = parse_part(pr.text)
            if not got:
                raise RuntimeError("empty part")
            entries.extend(got)
        except Exception as e:  # keep going; mark the run as partial
            failed.append(f"{u}: {type(e).__name__}")
    if failed:
        COMPLETE = False
        EXTRA["failed_parts"] = failed[:40]
    if len(failed) > len(parts) // 2:
        raise RuntimeError(f"{len(failed)} of {len(parts)} sitemap parts failed")
    seen, items = set(), []
    for e in entries:
        d = describe(e)
        if d["rec"]["id"] in seen or not d["rec"]["cc"]:
            continue
        seen.add(d["rec"]["id"])
        items.append(d)
    recs, stats = classify(items)
    EXTRA["entries"] = len(entries)
    EXTRA["kinds"] = stats
    # compare with TailHarbor's own dog count per country (one page per country)
    ours = defaultdict(int)
    for x in recs:
        ours[x["cc"]] += 1
    check = {}
    for cc in sorted(ours, key=lambda c: -ours[c]):
        slug = COUNTRY_SLUG.get(cc)
        if not slug:
            continue
        try:
            cr = f.get(f"https://tailharbor.eu/adopt/{slug}/dogs", timeout=60)
            m = re.search(r'totalCount\\*"\s*:\s*(\d+)', cr.text) or re.search(r"([\d,]+) dogs are looking", cr.text)
            check[cc] = [ours[cc], int(m.group(1).replace(",", "")) if m else None]
        except Exception as e:
            check[cc] = [ours[cc], f"{type(e).__name__}"]
    EXTRA["check_vs_tailharbor"] = check
    return recs
