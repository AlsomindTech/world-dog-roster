"""Look at candidate websites from the GitHub runner: robots.txt answer, page status, size, pictures, newest dates.

Reads scraper/discover_list.txt (key<TAB>url per line). Writes probe-out/report.txt and probe-out/raw/<key>.gz.
"""
import gzip
import os
import re
import sys
import time
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "probe-out"
os.makedirs(f"{OUT}/raw", exist_ok=True)
f = Fetcher(delay=1.0, timeout=45)
lines = []
DATE = re.compile(r"(20[12]\d)[-/.年](\d{1,2})[-/.月](\d{1,2})")


def log(s):
    print(s, flush=True)
    lines.append(s)


seen_robots = set()
for raw in open(os.path.join(HERE, "discover_list.txt"), encoding="utf-8"):
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        continue
    key, url = raw.split(None, 1)
    if key == "source":  # run one source reader the way the daily run does
        import importlib
        t = time.time()
        try:
            mod = importlib.import_module(f"scraper.sources.{url.strip()}")
            recs = mod.fetch(f)
            photo = [x for x in recs if x.get("photo")]
            helps = sum(1 for x in photo if x.get("list") == "help")
            newest = max((x.get("since") or "" for x in photo), default="")
            log(f"OK   source {url}: {len(photo)} dogs with photo (help list {helps}, adoption {len(photo) - helps}) "
                f"newest={newest or '-'} {time.time() - t:.0f}s extra={getattr(mod, 'EXTRA', {})} "
                f"e.g. {[(x['name'], x['photo'][:70]) for x in photo[:2]]}")
            os.makedirs(f"{OUT}/sources", exist_ok=True)
            import json
            with open(f"{OUT}/sources/{url.strip()}.json", "w", encoding="utf-8") as fh:
                json.dump(photo, fh, ensure_ascii=False, indent=0)
        except Exception as e:
            log(f"FAIL source {url}: {type(e).__name__}: {str(e)[:200]}")
        continue
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in seen_robots:
        seen_robots.add(base)
        try:
            r = f.s.get(base + "/robots.txt", timeout=20)
            with gzip.open(f"{OUT}/raw/robots_{p.netloc}.gz", "wb") as g:
                g.write(r.content[:200000])
        except Exception as e:
            log(f"     robots {p.netloc}: {type(e).__name__}")
    t = time.time()
    try:
        ok = f.allowed(url)
        if not ok:
            log(f"NO   {key}: robots.txt says no ({f.robots_status.get(base)}) {url}")
            continue
        r = f.get(url, timeout=60)
        body = r.content[:8_000_000]
        with gzip.open(f"{OUT}/raw/{key}.gz", "wb") as g:
            g.write(body)
        text = r.text if len(r.content) < 8_000_000 else body.decode("utf-8", "replace")
        imgs = len(re.findall(r"<img\b", text, re.I))
        dates = sorted({f"{y}-{int(m):02d}-{int(d):02d}" for y, m, d in DATE.findall(text)
                        if 1 <= int(m) <= 12 and 1 <= int(d) <= 31})
        title = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
        log(f"{'OK  ' if r.status_code == 200 else 'BAD '} {key}: {r.status_code} {len(r.content)}B {time.time() - t:.1f}s "
            f"ct={r.headers.get('content-type', '-')[:40]} head={r.content[:4].hex()} "
            f"img={imgs} newest={dates[-3:] if dates else '-'} final={r.url[:90]} "
            f"title={(title.group(1).strip()[:60] if title else '-')!r}")
    except Exception as e:
        log(f"FAIL {key}: {type(e).__name__}: {str(e)[:150]} {url}")

with open(f"{OUT}/report.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
