"""Probe candidate sources from the GitHub runner and save raw samples for parser work.

Writes probe-out/report.txt plus raw bodies (gzip) in probe-out/raw/.
"""
import gzip
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402

OUT = "probe-out"
os.makedirs(f"{OUT}/raw", exist_ok=True)
f = Fetcher(delay=1.0)
lines = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


TARGETS = [
    # name, url, check_robots, timeout
    ("tw_api_top2", "https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL&$top=2", True, 60),
    ("moco_api", "https://data.montgomerycountymd.gov/resource/e54u-qx42.json?$limit=3", True, 60),
    ("th_robots", "https://tailharbor.eu/robots.txt", False, 60),
    ("th_img_index", "https://tailharbor.eu/sitemap-images", True, 120),
    ("th_img_part0", "https://tailharbor.eu/sitemap-images?part=0", True, 300),
    ("th_country_ro", "https://tailharbor.eu/adopt/romania/dogs", True, 60),
    ("th_shelter_p2", "https://tailharbor.eu/shelters/hunderettung-europa?page=2", True, 60),
    ("jmty_robots", "https://jmty.jp/robots.txt", False, 60),
    ("jmty_p1", "https://jmty.jp/all/pet-dog", True, 60),
    ("jmty_p2", "https://jmty.jp/all/pet-dog/p-2", True, 60),
    ("soidog_robots", "https://www.soidog.org/robots.txt", False, 60),
    ("soidog_list", "https://www.soidog.org/adopt-a-dog", True, 60),
    ("soidog_p1", "https://www.soidog.org/adopt-a-dog?page=1", True, 60),
    ("battersea_robots", "https://www.battersea.org.uk/robots.txt", False, 60),
    ("battersea_list", "https://www.battersea.org.uk/dogs/dog-rehoming-gallery", True, 60),
    ("battersea_p1", "https://www.battersea.org.uk/dogs/dog-rehoming-gallery?page=1", True, 60),
    ("rescueme_robots", "https://dog.rescueme.org/robots.txt", False, 60),
    ("rescueme_home", "https://dog.rescueme.org/", True, 60),
    ("rescueme_ca", "https://dog.rescueme.org/California", True, 60),
    ("adoptapet_index", "https://www.adoptapet.com/sitemaps/sitemapindex.xml", True, 60),
    ("adoptapet_pets7", "https://www.adoptapet.com/sitemaps/pets_7.xml.gz", True, 120),
    ("petrescue_index", "https://www.petrescue.com.au/sitemaps/listings/sitemap.xml", True, 60),
    ("petrescue_sm", "https://www.petrescue.com.au/sitemaps/listings/1224615/sitemap.xml", True, 60),
    ("petrescue_list", "https://www.petrescue.com.au/listings/search/dogs", True, 60),
    ("pethome_robots", "https://www.pet-home.jp/robots.txt", False, 60),
    ("pethome_dogs", "https://www.pet-home.jp/dogs/", True, 60),
    ("dogstrust_robots", "https://www.dogstrust.org.uk/robots.txt", False, 60),
    ("dogstrust_list", "https://www.dogstrust.org.uk/rehoming/dogs", True, 60),
    ("rspca_robots", "https://www.rspca.org.uk/robots.txt", False, 60),
]

summary = {}
for name, url, rob, tmo in TARGETS:
    t = time.time()
    try:
        allowed = f.allowed(url)
        if rob and not allowed:
            log(f"[{name}] ROBOTS DISALLOW {url}")
            summary[name] = {"url": url, "robots": False}
            continue
        r = f.get(url, check_robots=False, timeout=tmo)
        body = r.content
        if url.endswith(".gz") or body[:2] == b"\x1f\x8b":
            try:
                body = gzip.decompress(body)
            except Exception:
                pass
        ctype = r.headers.get("content-type", "")
        with gzip.open(f"{OUT}/raw/{name}.gz", "wb") as fh:
            fh.write(body[:60_000_000])
        text = body[:300000].decode(r.encoding or "utf-8", errors="replace")
        imgs = re.findall(r"<img[^>]+>", text)[:5]
        log(f"[{name}] {r.status_code} {ctype} {len(body)}B {time.time()-t:.1f}s robots_ok={allowed} url={r.url}")
        log("   first:", re.sub(r"\s+", " ", text[:500]))
        for im in imgs:
            log("   img:", im[:300])
        summary[name] = {"url": url, "status": r.status_code, "ctype": ctype, "bytes": len(body), "robots": allowed,
                         "seconds": round(time.time() - t, 1), "urls": text.count("<url>"),
                         "image_tags": text.count("<image:image>")}
    except Exception as e:
        log(f"[{name}] ERROR {type(e).__name__}: {e}")
        summary[name] = {"url": url, "error": f"{type(e).__name__}: {e}"}

with open(f"{OUT}/report.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
with open(f"{OUT}/summary.json", "w", encoding="utf-8") as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=1)
print("requests made:", f.count)
