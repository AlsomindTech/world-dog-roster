"""Does the address of an animal's photo really give a photo of that animal?

Shelters leave addresses that do not open any more, or put one picture ("no photo yet", a drawing) in the place of many photos.
An animal without a real photo belongs to level 2 (data/nophoto.json), not on the page. Three signs are used:
  1. the name of the picture says it: noimage.jpg, Photo-Not-Available-cat.gif, default_cat.png;
  2. one address, or the very same file under several addresses, stands on several animals that are not of one family;
  3. the address was opened and gave no picture.
Every photo of the sources with at most OPEN_MAX animals is opened once, and again after ten to seventeen days (an address that gave
no photo: every day). Only the first part of a file is read. What was found is kept in state/photos.tsv. When many photos of one
source stop opening on one day, the website refuses this machine or is down: then nothing is concluded about its photos (the
daily spot check in run.py judges the source).
"""
import collections
import datetime as dt
import hashlib
import os
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlparse

from scraper.common import Fetcher

OPEN_MAX = 700  # posting boards with thousands of animals are not opened one by one
AGAIN = 10  # days
HEAD = 65536  # bytes read of a photo: enough to know the same file again
SMALL = 15000  # bytes: a picture this small, and half as big as the source's photos usually are, is a sign when two animals have it
UNREAD_DAYS = 3  # an address that did not answer on so many days, while the source's other photos did, gives no photo
NAMED = re.compile(r"(?<![a-z])no[-_ ]?(?:image|photo|pic|picture|foto|img)s?(?![a-z])|(?:photo|image|picture|foto)s?[-_ ]?(?:not|un)[-_ ]?avail|place[-_]?holder|"
                   r"default[-_]?(?:dog|cat|animal|image|pet)(?![a-z])|coming[-_ ]?soon|(?<![a-z])(?:sin|sans|kein|ohne|brak|geen|senza)[-_ ]?(?:foto|photo|bild|zdj|imagen)|"
                   r"^(?:pies|kot)-paluch-", re.I)  # the last one: the drawing of the Warsaw shelter
PICTURE = (b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"BM")


def named_none(url):
    """True when the name of the picture says that it is not a photo of an animal."""
    return NAMED.search(unquote(urlparse(url or "").path.rsplit("/", 1)[-1])) is not None


def months(age):
    m = re.fullmatch(r"約?(?:(\d+)歲)?(?:(\d+)個月)?", age or "")
    return int(m.group(1) or 0) * 12 + int(m.group(2) or 0) if m and (m.group(1) or m.group(2)) else None


def shared(rows, small=False):
    """True when a picture that stands on all these animals is no photo of them. A family often shares one photo: brothers and
    sisters of the same age (a month more or less), a mother and her young that came in on the same day."""
    names = {(r.get("name") or "").strip().lower() for r in rows}  # one animal entered twice keeps its photo
    ages, days = [months(r.get("age")) for r in rows], {r.get("since") or "" for r in rows}
    if len(names) < 2 or (None not in ages and max(ages) - min(ages) <= 1):
        return False
    return small or (len(names) >= 3 and (len(days) > 1 or "" in days))


def look(g):
    """(is it a picture, its size, its mark) of an opened address. The mark is the same for the same file."""
    kind = g.headers.get("content-type", "").lower()
    head = b""
    for part in g.iter_content(8192):
        head += part
        if len(head) >= HEAD:
            break
    size = int(g.headers.get("content-length") or 0) or len(head)
    picture = head.startswith(PICTURE) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP") or head[4:8] == b"ftyp" or (kind.startswith("image/") and len(head) > 100)
    if kind.startswith("text/"):
        picture = False
    return picture, size, hashlib.md5(head[:HEAD] + str(size).encode()).hexdigest()[:12]


def open_all(rows, seconds, workers=16):
    """rows: [(id, address)]. Many websites side by side, the photos of one one after another. {id: ("ok", size, mark) | ("none", ...) | ("unread", ...)}"""
    stop, sites, out = time.time() + seconds, {}, {}
    for row in rows:
        sites.setdefault(urlparse(row[1]).netloc, []).append(row)

    def one_site(part):
        f, bad = Fetcher(delay=0.6, timeout=25), 0
        for key, url in part:
            if time.time() > stop or bad >= 6:  # not asked today; it stays as it was
                return
            try:
                g = f.get(url, retries=0, stream=True, check_robots=False)  # the way a browser shows it on a page
                try:
                    if g.status_code == 200:
                        picture, size, mark = look(g)
                        out[key] = ("ok" if picture else "none", size, mark)
                    else:
                        out[key] = ("none" if g.status_code in (400, 401, 403, 404, 410) else "unread", 0, "")
                finally:
                    g.close()
            except Exception:
                out[key] = ("unread", 0, "")
            bad = bad + 1 if out[key][0] == "unread" else 0

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one_site, sorted(sites.values(), key=len, reverse=True)))
    return out


def load(path):
    """({id: [key of the address, day, result, size, mark]}, {marks of pictures that are not photos})"""
    seen, signs = {}, set()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                x = line.rstrip("\n").split("\t")
                if x[0] == "#":
                    signs.add(x[1])
                elif len(x) == 6:
                    seen[x[0]] = [x[1], x[2], x[3], int(x[4] or 0), x[5]]
    except (OSError, ValueError, IndexError):
        pass
    return seen, signs


def save(path, seen, signs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.writelines(f"#\t{x}\n" for x in sorted(signs))
        fh.writelines("\t".join([k, *map(str, v)]) + "\n" for k, v in sorted(seen.items()))


def address_key(url):
    return hashlib.md5((url or "").encode()).hexdigest()[:8]


def check(current, reports, read_now, path, today, seconds):
    """Takes the photo off the animals whose address gives none. Returns {source: {"opened", "none", "unread", "names"}}."""
    seen, signs = load(path)
    told = collections.defaultdict(lambda: {"opened": 0, "none": 0, "unread": 0, "names": []})

    def off(r):
        told[r.get("src")]["none"] += 1
        told[r.get("src")]["names"].append(f"{r.get('name')} {r['photo']}"[:160])
        r["photo"], r["tier"] = "", 2

    mine = {k: r for k, r in current.items() if r.get("photo") and r.get("tier", 1) == 1 and not r.get("adopted_on")
            and r.get("status") not in ("adopted", "reserved", "maybe")}
    by_address = collections.defaultdict(list)
    for r in mine.values():
        by_address[(r.get("src"), r["photo"])].append(r)
    for (_, url), rows in by_address.items():
        if named_none(url) or shared(rows):
            for r in rows:
                off(r)
    mine = {k: r for k, r in mine.items() if r["photo"]}

    size = collections.Counter(r.get("src") for r in mine.values())
    good = {x["id"] for x in reports if x.get("ok") and x["id"] in read_now and (x.get("spot_check") or {}).get("passed", True)}
    now = dt.date.fromisoformat(today)

    def due(k, r):
        was = seen.get(k)
        if not was or was[0] != address_key(r["photo"]) or was[2] != "ok" or was[4] in signs:
            return True
        return (now - dt.date.fromisoformat(was[1])).days >= AGAIN + int(address_key(k), 16) % 8

    rows = [(k, r["photo"]) for k, r in mine.items() if r.get("src") in good and size[r["src"]] <= OPEN_MAX and r.get("checked") == today and due(k, r)]
    rows.sort(key=lambda x: (x[0] in seen, x[0]))  # the ones never opened first, in case the time does not last
    found = open_all(rows, seconds)
    before = {k: seen[k] for k in found if k in seen and seen[k][0] == address_key(mine[k]["photo"])}  # what was known about the same address
    count = collections.defaultdict(collections.Counter)
    for k, (result, _, _) in found.items():
        if k not in before or before[k][2] != "none":  # the known bad ones are asked every day: they say nothing about today
            count[mine[k]["src"]][result] += 1
    doubt = {s for s, c in count.items() if c["none"] + c["unread"] > (max(3, 0.25 * sum(c.values())) if c["ok"] else 0)}
    # photos of the same sources that opened on an earlier day: when they open today, the website lets us in and the others are bad
    proof = {s: [k for k, r in mine.items() if r["src"] == s and k not in found and k in seen and seen[k][2] == "ok" and seen[k][4] not in signs][:4] for s in doubt}
    again = open_all([(k, mine[k]["photo"]) for v in proof.values() for k in v], 120)
    refused = {s for s in doubt if (2 * sum(again.get(k, ("",))[0] == "ok" for k in proof[s]) < len(proof[s]) if proof[s] else sum(count[s].values()) > 1)}
    for k, (result, n, mark) in found.items():
        s, was = mine[k]["src"], before.get(k)
        told[s]["opened"] += 1
        told[s]["unread"] += result == "unread"
        if result != "ok" and (s in refused or (result == "unread" and was and was[2] == "none")):
            continue  # it stays as it was
        if result == "unread":
            days = int(was[2][6:]) + (was[1] != today) if was and was[2].startswith("unread") else 1
            result = "none" if days >= UNREAD_DAYS else f"unread{days}"
        seen[k] = [address_key(mine[k]["photo"]), today, result, n, mark]

    # the same file under several addresses, and pictures that an earlier day showed to be no photos
    same = collections.defaultdict(list)
    for k, r in mine.items():
        was = seen.get(k)
        if was and was[0] == address_key(r["photo"]) and was[2] == "ok" and was[4]:
            same[(r["src"], was[4], was[3])].append(r)
    sizes = collections.defaultdict(list)
    for (s, _, n), group in same.items():
        sizes[s] += [n] * len(group)
    for (s, mark, n), group in same.items():
        if shared(group, small=n < SMALL and n < 0.5 * statistics.median(sizes[s])):
            signs.add(mark)
    for k, r in mine.items():
        was = seen.get(k)
        if was and was[0] == address_key(r["photo"]) and (was[2] == "none" or was[4] in signs):
            off(r)
    save(path, {k: v for k, v in seen.items() if k in current}, signs)
    for s in refused:
        told[s]["refused"] = True
    return {k: {**v, "names": v["names"][:12]} for k, v in told.items()}
