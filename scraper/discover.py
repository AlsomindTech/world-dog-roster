"""Look at candidate websites from the GitHub runner: robots.txt answer, page status, size, pictures, newest dates.

Reads scraper/discover_list.txt (key<TAB>url per line). Writes probe-out/report.txt and probe-out/raw/<key>.gz.
A key that ends with "+" is a site's front page: the links on it that look like the dog adoption list are
also opened (at most 3, same site only, robots.txt still applies) and saved as <key>~1.gz, <key>~2.gz ...
Links to shared adoption-list services (Shelterluv, ShelterManager, Petfinder ...) found on any page are logged.
The whole check stops starting new pages after 24 minutes, so the report is always saved.
"""
import gzip
import os
import re
import sys
import time
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "probe-out"
os.makedirs(f"{OUT}/raw", exist_ok=True)
f = Fetcher(delay=1.0, timeout=25)
lines = []
DATE = re.compile(r"(20[12]\d)[-/.年](\d{1,2})[-/.月](\d{1,2})")
START = time.time()
BUDGET = 24 * 60
# words that a link to a dog adoption list usually has, in the languages we read
LINKWORD = re.compile(
    r"adopt|adop[cç]|adoz|adoç|rehom|re-hom|vermitt|zuhause|hunde|\bhund|chiens?\b|perros?\b|\bcani\b|\bcane\b|"
    r"\bpsy\b|\bpsi\b|\bpsa\b|honden|hundar|hunder|koir|kutya|örökbe|caini|câini|sahiplen|köpek|собак|пристр|"
    r"\bdogs\b|posvoj|udomi|osvoj|koerad|suņ|šun|zwierz|zvier|zvír|zvir|σκυλ|υιοθ|find-a-pet|findapet|available|our-dogs|"
    r"譲渡|里親|飼い主|犬|입양|강아지|반려견|領養|認養", re.I)
NOTWORD = re.compile(r"\bcats?\b|katze|\bchats?\b|gatos?\b|gatti|\bkot|mačk|猫|고양이|facebook|instagram|twitter|"
                     r"youtube|tiktok|login|cart|shop|donat|spende|news|blog|mailto:|tel:|\.pdf|\.jpe?g|\.png|#",
                     re.I)
CATWORD = re.compile(r"katze|\bcats?\b|\bchats?\b|gatos?\b|\bgatti\b|koty\b|katten\b|\bpoezen|katter\b|\bkatte|macsk|cica\b|猫|貓|고양이", re.I)
OTHERWORD = re.compile(r"kleintier|kaninchen|v[öo]e?gel|nager|exoten|reptil|bauernhof|huf-und|konijn|knaag|vogel|overige|lapin|\bnacs?\b|"
                       r"rongeur|oiseau|[ée]quid|chevaux|conejo|otros-|\baves\b|exotic|rabbit|bunn(?:y|ies)|small[-_ ]?(?:animal|pet)|\bbirds?\b|"
                       r"horse|equine|farm|reptile|guinea|other[-_ ]?animal|kr[oó]lik|gryzo|\binne\b|kanin|gnaver|fugle?|conigl|"
                       r"うさぎ|ウサギ|小動物|その他の動物|토끼|兔", re.I)
PLATFORM = re.compile(r"(?:shelterluv\.com|sheltermanager\.com|petfinder\.com|petango\.com|24petconnect\.com|"
                      r"petstablished\.com|rescuegroups\.org|adoptapet\.com|shelterbuddy\.com|petpoint|"
                      r"tierheimsoftware|tiervermittlung)[^\"'<>\s]{0,120}", re.I)


def log(s):
    print(s, flush=True)
    lines.append(s)


def out_of_time():
    return time.time() - START > BUDGET


seen_robots = set()


def robots_copy(p):
    base = f"{p.scheme}://{p.netloc}"
    if base in seen_robots:
        return
    seen_robots.add(base)
    try:
        r = f.s.get(base + "/robots.txt", timeout=15)
        with gzip.open(f"{OUT}/raw/robots_{p.netloc}.gz", "wb") as g:
            g.write(r.content[:200000])
    except Exception as e:
        log(f"     robots {p.netloc}: {type(e).__name__}")


def look(key, url, indent=""):
    """Open one page; save it; log one line. Returns the page text, or "" when it was not read."""
    p = urlparse(url)
    robots_copy(p)
    t = time.time()
    try:
        if not f.allowed(url):
            log(f"{indent}NO   {key}: robots.txt says no ({f.robots_status.get(f'{p.scheme}://{p.netloc}')}) {url}")
            return ""
        r = f.get(url, timeout=25, retries=0)
        body = r.content[:8_000_000]
        with gzip.open(f"{OUT}/raw/{key}.gz", "wb") as g:
            g.write(body)
        text = r.text if len(r.content) < 8_000_000 else body.decode("utf-8", "replace")
        imgs = len(re.findall(r"<img\b", text, re.I))
        dates = sorted({f"{y}-{int(m):02d}-{int(d):02d}" for y, m, d in DATE.findall(text)
                        if 1 <= int(m) <= 12 and 1 <= int(d) <= 31})
        title = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
        log(f"{indent}{'OK  ' if r.status_code == 200 else 'BAD '} {key}: {r.status_code} {len(r.content)}B "
            f"{time.time() - t:.1f}s ct={r.headers.get('content-type', '-')[:40]} head={r.content[:4].hex()} "
            f"img={imgs} newest={dates[-3:] if dates else '-'} final={r.url[:90]} "
            f"title={(title.group(1).strip()[:60] if title else '-')!r}")
        plats = sorted({m.group(0)[:90] for m in PLATFORM.finditer(text)})
        if plats:
            log(f"{indent}     uses: {plats[:4]}")
        cats = {}
        for m in re.finditer(r"<a\b[^>]*?href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", text, re.I | re.S):
            if CATWORD.search(m.group(1)) or CATWORD.search(re.sub(r"<[^>]+>", " ", m.group(2))[:80]):
                cats.setdefault(urljoin(r.url, m.group(1).strip())[:140], None)
        if cats:
            log(f"{indent}     cat links ({len(cats)}): {sorted(cats, key=len)[:6]}")
        others = {}
        for m in re.finditer(r"<a\b[^>]*?href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", text, re.I | re.S):
            if OTHERWORD.search(m.group(1)) or OTHERWORD.search(re.sub(r"<[^>]+>", " ", m.group(2))[:80]):
                others.setdefault(urljoin(r.url, m.group(1).strip())[:140], None)
        if others:
            log(f"{indent}     other-animal links ({len(others)}): {sorted(others, key=len)[:10]}")
        return text if r.status_code == 200 else ""
    except Exception as e:
        log(f"{indent}FAIL {key}: {type(e).__name__}: {str(e)[:150]} {url}")
        return ""


def list_links(text, url):
    """Links on a front page that look like the dog adoption list, best first (same site only)."""
    host = urlparse(url).netloc.lower()
    site = host[4:] if host.startswith("www.") else host
    found = {}
    for m in re.finditer(r"<a\b[^>]*?href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", text, re.I | re.S):
        href, label = m.group(1).strip(), re.sub(r"<[^>]+>", " ", m.group(2))
        label = re.sub(r"\s+", " ", label).strip()[:80]
        link = urljoin(url, href)
        lp = urlparse(link)
        if lp.scheme not in ("http", "https") or not lp.netloc.lower().endswith(site):
            continue
        if link.rstrip("/") == url.rstrip("/") or NOTWORD.search(href) or NOTWORD.search(label):
            continue
        score = len(LINKWORD.findall(href)) * 2 + len(LINKWORD.findall(label))
        if score:
            link = link.split("#")[0]
            found[link] = max(found.get(link, 0), score)
    return [u for u, _ in sorted(found.items(), key=lambda kv: -kv[1])]


for raw in open(os.path.join(HERE, "discover_list.txt"), encoding="utf-8"):
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        continue
    if out_of_time():
        log(f"SKIP (time) {raw[:120]}")
        continue
    key, url = raw.split(None, 1)
    url = url.strip()
    if key == "species":  # which animals the "source" lines below are read for: dog (when not given), cat or other
        os.environ["SPECIES"] = url
        for m in [m for m in sys.modules if m.startswith("scraper.") and m != "scraper.common"]:
            del sys.modules[m]  # the readers are loaded again for these animals
        continue
    if key == "source":  # run one source reader the way the daily run does
        import importlib
        t = time.time()
        try:
            mod = importlib.import_module(f"scraper.sources.{url}")
            f.share = bool(getattr(mod, "SHARED", False))
            recs = mod.fetch(f)
            from scraper.species import OTHER, SPECIES
            from scraper.words import not_offered
            taken = [x["id"] for x in recs if not_offered(x.get("name"), x.get("note"))]
            opened, count = 0, {}
            if OTHER:
                import collections
                from scraper import kinds
                recs, opened = kinds.settle(f, recs, {})
                count = dict(collections.Counter(x["kind"] for x in recs).most_common())
            photo = [x for x in recs if x.get("photo")]
            helps = sum(1 for x in photo if x.get("list") == "help")
            newest = max((x.get("since") or "" for x in photo), default="")
            log(f"OK   {SPECIES} source {url}: {len(photo)} animals with photo (help list {helps}, adoption {len(photo) - helps}) "
                f"no photo {len(recs) - len(photo)} newest={newest or '-'} {time.time() - t:.0f}s "
                f"extra={getattr(mod, 'EXTRA', {})} kinds={count} opened={opened} taken_by_words={len(taken)} e.g. {[(x['name'], (x.get('photo') or '')[:70]) for x in recs[:2]]}")
            os.makedirs(f"{OUT}/sources", exist_ok=True)
            import json
            with open(f"{OUT}/sources/{SPECIES}_{url}.json", "w", encoding="utf-8") as fh:
                json.dump(recs, fh, ensure_ascii=False, indent=0)
        except Exception as e:
            log(f"FAIL source {url}: {type(e).__name__}: {str(e)[:200]}")
        continue
    follow = key.endswith("+")
    key = key.rstrip("+")
    text = look(key, url)
    if follow and text:
        links = list_links(text, url)
        log(f"     links: {links[:6]}")
        for i, link in enumerate(links[:3], 1):
            if out_of_time():
                break
            look(f"{key}~{i}", link, indent="  ")

with open(f"{OUT}/report.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
