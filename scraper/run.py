"""Daily run: fetch every source, compare with the previous run, write site data.

Everything is written under SITE_DIR (default: ./site), which the workflow publishes as the web page
and also keeps in the 'state' branch so the next run can compare with it:
  data/summary.json            totals, per-country and per-source counts, run time
  data/c/<CC>-<n>.json         dog records per country, in chunks
  data/events.json             recent changes: adopted / left the list / reserved
  data/history.json            one line per day: totals and changes
  data/help.json               help list: sick / injured / disabled dogs needing support (never also in the adoption list)
  data/nophoto.json            level 2: single dogs without a photo
  data/orgs.json               level 3: organisations (no single-dog data)
  data/game/                   files for other programs: only records confirmed valid (see manifest.json)
  state/first_seen.tsv         id -> first and last day seen
  state/photos.tsv             which photo addresses were opened, when, and what they gave (see photos.py)
With SPECIES=cat the same program makes the cat list, under SITE_DIR/cat/, and with SPECIES=other the list of all other
animals (rabbits, birds, tortoises, horses ...), under SITE_DIR/other/ (see species.py); that one also has
  data/kinds.json              the kinds of animals on the list: their names in the page languages and how many of each
"""
import collections
import datetime as dt
import glob
import importlib
import json
import os
import random
import re
import sys
import time
from urllib.parse import urlparse
import traceback

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper import ages, kinds, ownpage, photos, titles  # noqa: E402
from scraper.common import Fetcher, clean  # noqa: E402
from scraper.countries import COUNTRY_ZH  # noqa: E402
from scraper.forms import NO_BREED  # noqa: E402
from scraper.species import CAT, OTHER, pick, site_dir, zh  # noqa: E402
from scraper.translate import breed_info  # noqa: E402  (breed table)
from scraper.words import SPONSOR, not_offered, says_none  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.abspath(os.environ.get("SITE_DIR") or os.path.join(ROOT, "site"))
DOCS = os.path.join(site_dir(SITE), "data")
STATE = os.path.join(site_dir(SITE), "state")
CHUNK = 2000
KEEP_EVENT_DAYS = 60
STATE_VERSION = 2  # raise when record ids change; the next run then starts fresh (no change events)
# Taiwan Adoption Map (meetpets) and TailHarbor are no longer read: the first site is no longer maintained, and
# TailHarbor is an index of other sites, so its dog pages are not the dogs' own pages on the original site.
SOURCES = ["taiwan_moa", "spca_tw", "cawia", "doghome", "thara", "artt", "montgomery", "rescueme", "jmty",
           "soidog", "battersea", "cuddly", "gunma", "ark", "kara", "peacewanko",
           "tierheim_muenchen", "tierheim_hamburg", "veeweyde", "spa_lyon", "bardot",
           "napaluchu", "krakow", "wroclaw", "poznan", "anaa", "tierheim_bremen", "tierschutz_austria",
           "adopteereendier", "sanscollier", "utrecht", "hundstallet", "dyrenes", "malaga", "chibawan", "gyeonggi", "rex",
           "save_the_dogs",
           "zaragoza", "kingcounty", "koeln_zollstock", "tierheim_karlsruhe", "tirol", "salzburg", "berner_tierschutz", "manytears", "hope_rescue", "birmingham_dogs",
           "edch", "woodgreen", "secondechance", "austin_pets", "toronto_humane", "calgary_humane", "sydney_dch", "lost_dogs_home", "milagros",
           "omusubi", "tbb_basel", "montreal_spca", "spca_hk", "spca_sg",
           # shelters that a city, county or prefecture runs itself
           "cat_kumamoto", "kumamoto_city", "hiroshima_pref", "hiroshima_city", "cat_okinawa", "cat_asahikawa",
           "kochi", "sacramento", "monterey", "ventura", "harris", "orange_nc", "multnomah", "toronto_city", "calgary_city", "cardiff", "dundee",
           "dresden", "dortmund", "tierquartier", "blacktown", "campbelltown", "au_councils", "orgs"]
# the sources that also have cats, and the ones that have only cats
CAT_SOURCES = ["taiwan_moa", "spca_tw", "doghome", "artt", "montgomery", "kingcounty", "zaragoza", "rescueme", "cuddly", "battersea", "ark", "kara", "gyeonggi", "gunma",
               "tierheim_muenchen", "tierheim_hamburg", "tierheim_bremen", "tierheim_karlsruhe", "koeln_zollstock", "tierschutz_austria", "tirol", "salzburg", "berner_tierschutz",
               "adopteereendier", "sanscollier", "veeweyde", "utrecht", "dyrenes", "spa_lyon", "bardot", "secondechance", "napaluchu", "krakow", "wroclaw", "poznan", "anaa", "malaga",
               "woodgreen", "edch", "austin_pets", "toronto_humane", "calgary_humane", "sydney_dch", "lost_dogs_home", "chibawan", "omusubi",
               "cat_nspca", "cat_uspca", "cat_spca_il", "cat_okinawa", "cat_kumamoto", "cat_asahikawa", "cat_hamamatsu", "cat_katthem", "cat_spca_nz", "cat_neco_republic", "tbb_basel", "montreal_spca",
               "spca_hk", "spca_sg", "hiroshima_city", "kochi", "sacramento", "monterey", "ventura", "harris", "orange_nc", "multnomah", "toronto_city", "calgary_city",
               "dresden", "tierquartier", "blacktown", "campbelltown", "au_councils"]
# the sources that also have other animals, and the ones that have only other animals
OTHER_SOURCES = ["taiwan_moa", "loverabbit", "cuddly", "montgomery", "kingcounty", "rescueme", "secondechance", "adopteereendier", "dyrenes", "tierheim_muenchen", "tierheim_hamburg",
                 "tierheim_bremen", "tierheim_karlsruhe", "koeln_zollstock", "tierschutz_austria", "tirol", "salzburg", "berner_tierschutz", "tbb_basel", "veeweyde", "spa_lyon",
                 "poznan", "wroclaw", "kroliki", "azyl_torun", "anaa", "woodgreen", "manytears", "worldhorsewelfare", "redwings", "cat_nspca", "austin_pets", "ebr_oregon",
                 "toronto_humane", "calgary_humane", "montreal_spca", "ottawa_humane", "cat_spca_nz", "sydney_dch", "ark", "cat_asahikawa", "tsubasa", "nagano", "kara", "gyeonggi",
                 "spca_hk", "spca_sg", "mickaboo", "rabbitrescue_ca", "sacramento", "monterey", "ventura", "harris", "orange_nc", "toronto_city", "calgary_city", "dresden", "tierquartier", "blacktown",
                 "campbelltown", "au_councils"]
if CAT:
    SOURCES = CAT_SOURCES
if OTHER:
    SOURCES = OTHER_SOURCES
ONLY = [s for s in os.environ.get("ONLY_SOURCES", "").split(",") if s]
if ONLY:  # a list written for both runs: each run reads the ones it has
    ONLY = [s for s in ONLY if s in SOURCES] or ["none"]

TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()  # Taipei date
# A dog that was on our list and that the source then clearly marks as adopted stays on the page with an
# "adopted" label for this many days. Dogs that only disappear, or were already adopted when first read, are hidden.
ADOPTED_KEEP_DAYS = 30


def page_words(f):
    """What the page that was read last shows, as plain text."""
    if f.page is None:
        return ""
    soup = BeautifulSoup(f.page.text, "lxml")
    for x in soup(["script", "style", "template", "noscript"]):
        x.decompose()
    return clean(soup.get_text(" "))


def list_says_none(f):
    """Whether that page says in words that there are no such animals now."""
    return says_none(page_words(f), pick("dog", "cat", "other"))


def load_prev():
    prev = {}
    extra = [os.path.join(DOCS, x) for x in ("help.json", "nophoto.json", "orgs.json")]
    for fn in glob.glob(os.path.join(DOCS, "c", "*.json")) + extra:
        try:
            for d in json.load(open(fn, encoding="utf-8")):
                prev[d["id"]] = d
        except Exception:
            pass
    return prev


def load_seen():
    seen = {}
    p = os.path.join(STATE, "first_seen.tsv")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                seen[parts[0]] = [parts[1], parts[2]]
    return seen


def check_words(recs):
    """Marks as reserved the animals whose name or card says that they are adopted, promised, on trial, paused or dead,
    whatever the reader of the source made of them; an animal for which the shelter only looks for sponsors goes to the
    help list. Returns how many were marked as reserved."""
    n = 0
    for r in recs:
        if r.get("status") not in ("listed", "available") or r.get("tier") == 3 or r.get("list") == "help":
            continue
        if not_offered(r.get("name"), r.get("note")) or titles.closed(r.get("name")):
            r["status"] = "reserved"
            n += 1
        elif SPONSOR.search(f"{r.get('name') or ''} {r.get('note') or ''}"):
            r["list"], r["status"] = "help", "help"
    return n


def main():
    if ONLY == ["none"]:
        print(f"none of the sources asked for is in the {pick('dog', 'cat', 'other-animal')} list; nothing to do")
        return
    prev = load_prev()
    seen = load_seen()
    try:
        prev_version = json.load(open(os.path.join(DOCS, "summary.json"), encoding="utf-8")).get("state_version", 1)
    except Exception:
        prev_version = None
    fresh = prev_version != STATE_VERSION
    if OTHER:  # a kind taken off the list (kinds.LISTED) does not count as animals that left
        prev = {k: v for k, v in prev.items() if kinds.listed(v)}
    prev_all = prev  # used to keep a failed source's records and the sources not read in this run
    if fresh:
        print(f"state version {prev_version} -> {STATE_VERSION}: starting fresh, no change events this run", flush=True)
        prev = {}
    f = Fetcher(delay=1.0)
    current, src_report, complete_scopes, aged_out = {}, [], {}, set()
    names = ONLY or SOURCES
    for name in names:
        t0 = time.time()
        mod = None
        try:
            mod = importlib.import_module(f"scraper.sources.{name}")
            f.share = bool(getattr(mod, "SHARED", False))
            f.known = [v["link"] for v in prev_all.values() if v.get("src") == name and v.get("link")]  # the animals' pages on our list until now
            try:
                f.page = None
                recs = mod.fetch(f)
            except RuntimeError as e:
                if not re.fullmatch(r"no [\w ]+ parsed", str(e)):
                    raise
                if not list_says_none(f):  # the report then tells what the site showed instead of its list
                    raise RuntimeError(f"{e}; the page ({len(f.page.text) if f.page is not None else 0} characters) shows: {page_words(f)[:160]}") from None
                recs = []
            finally:
                f.share = False
            none_now = not recs and list_says_none(f)  # the list itself says that there are none: they have all found a home
            if none_now:
                print(f"[{name}] the list says that it has no animals now", flush=True)
            ok_recs, ids = [], set()
            kind = "help" if getattr(mod, "LIST", "") == "help" else "adopt"
            by_words = check_words(recs) if kind != "help" else 0
            opened = 0
            if OTHER:  # learn the kind of the animals whose card does not say it
                recs, opened = kinds.settle(f, recs, prev_all)
            max_age = getattr(mod, "MAX_AGE_DAYS", None)  # posting boards: old posts are not counted as valid
            oldest = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=max_age)).isoformat() if max_age else ""
            # sources that give each dog's last change date: a dog whose record has not changed for this long is
            # no longer known to be valid
            max_upd = getattr(mod, "MAX_UPDATE_AGE_DAYS", None)
            oldest_upd = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=max_upd)).isoformat() if max_upd else ""
            too_old = 0
            not_listed = collections.Counter()  # animals of kinds that are not on the list of other animals
            for r in recs:
                if r["id"] in ids:
                    continue
                ids.add(r["id"])
                if OTHER and not kinds.listed(r):
                    not_listed[r["kind"]] += 1
                    continue
                if max_age and (len((r.get("since") or "")[:10]) < 10 or r["since"][:10] < oldest):
                    too_old += 1
                    aged_out.add(r["id"])
                    continue
                if max_upd and (len((r.get("updated") or "")[:10]) < 10 or r["updated"][:10] < oldest_upd):
                    too_old += 1
                    aged_out.add(r["id"])
                    continue
                r["src"] = name
                r["checked"] = TODAY  # seen on the source's current list today
                if kind == "help" or r.get("list") == "help":
                    r["list"] = "help"
                if r.get("tier") != 3:
                    r["tier"] = 1 if r.get("photo") else 2
                ok_recs.append(r)
            before = sum(1 for v in prev.values() if v.get("src") == name)
            if not fresh and not none_now and before >= 50 and len(ids) < before * 0.5:  # judged on everything read, before date limits
                raise RuntimeError(f"count fell from {before} to {len(ids)}; treated as a failed read")
            if OTHER and before >= 5 and not ids and not none_now:  # short lists: they may be empty for a time, but not from one day to the next
                raise RuntimeError(f"no animal read, {before} the day before; treated as a failed read")
            for r in ok_recs:
                current[r["id"]] = r
            t1 = [r for r in ok_recs if r["tier"] == 1]
            n_help = sum(1 for r in t1 if r.get("list") == "help")
            kind = "help" if n_help == len(t1) and t1 else ("both" if n_help else kind)
            rep = {"id": name, "name": mod.NAME, "url": mod.URL, "ok": True, "list": kind, "help_count": n_help,
                   "complete": bool(getattr(mod, "COMPLETE", True)), "count": len(t1),
                   "tier2": sum(1 for r in ok_recs if r["tier"] == 2), "tier3": sum(1 for r in ok_recs if r["tier"] == 3),
                   "too_old": too_old, "max_age_days": max_age, "max_update_age_days": max_upd, "seconds": round(time.time() - t0),
                   "read": TODAY,  # last day this source was read successfully (shown on the sources page)
                   "countries": [c for c, _ in collections.Counter(r.get("cc") or "XX" for r in ok_recs).most_common()]}
            scopes = getattr(mod, "COMPLETE_SCOPES", None)
            if scopes:
                complete_scopes[name] = set(scopes)
            extra = getattr(mod, "EXTRA", None)
            if extra:
                rep["extra"] = json.loads(json.dumps(extra, default=str))
            if by_words:
                rep["not_offered_by_words"] = by_words
            if OTHER:
                rep["kinds"] = dict(collections.Counter(r["kind"] for r in ok_recs).most_common())
                rep["kinds_not_listed"] = dict(not_listed.most_common())
                rep["pages_opened_for_kind"] = opened
            src_report.append(rep)
            print(f"[{name}] {len(ok_recs)} {pick('dogs', 'cats', 'other animals')} in {time.time()-t0:.0f}s complete={rep['complete']}", flush=True)
        except Exception as e:
            traceback.print_exc()
            # keep the previous records of a failed source, so they do not count as 'left' — but only dogs seen on
            # the source in the last 3 days; older ones are no longer known to be valid and are hidden
            fresh_from = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=2)).isoformat()
            kept = {k: v for k, v in prev_all.items() if v.get("src") == name
                    and (v.get("checked") or "") >= fresh_from or (v.get("src") == name and v.get("adopted_on"))}
            for k, v in kept.items():
                v = dict(v)
                v["stale"] = True
                current[k] = v
            src_report.append({"id": name, "name": getattr(mod, "NAME", name), "url": getattr(mod, "URL", ""),
                               "list": "help" if getattr(mod, "LIST", "") == "help" else "adopt", "ok": False, "count": len(kept), "error": f"{type(e).__name__}: {str(e)[:300]}",
                               "seconds": round(time.time() - t0),
                               "extra": json.loads(json.dumps(getattr(mod, "EXTRA", None) or {}, default=str))})
            print(f"[{name}] FAILED, kept {len(kept)} from previous run: {e}", flush=True)

    # sources not read in this run (ONLY_SOURCES set): keep their records as they are
    read_now = set(names)
    carried = 0
    for k, v in prev_all.items():
        if v.get("src") in SOURCES and v.get("src") not in read_now and k not in current:
            current[k] = dict(v)
            carried += 1
    if carried:
        print(f"kept {carried} records of sources not read in this run", flush=True)
        old_rep = {}
        try:
            old_rep = {x["id"]: x for x in json.load(open(os.path.join(DOCS, "summary.json"), encoding="utf-8"))["sources"]}
        except Exception:
            pass
        for sid in sorted({v.get("src") for v in prev_all.values()} - read_now):
            if sid in old_rep and sid in SOURCES:  # sources no longer used are not reported
                src_report.append(old_rep[sid])

    # records kept from an earlier run are checked too, so a word learned today works at once for every source
    n = check_words(current.values())
    if n:
        print(f"{n} kept records say on their card that they are not offered (any more): taken off the list", flush=True)

    for r in current.values():  # "5 lat", "born 2021-05-03", "Adult" ... in the one wording that the page and other programs read
        if (r.get("since") or "") > TODAY:  # a typing error on the site: "in the shelter since 2029-08-28"
            r["since"] = ""
        r["age"] = ages.believable(ages.plain(r.get("age"), TODAY), r.get("kind") or pick("dog", "cat"), r.get("note"))
        r["name"] = re.sub(r"[\s,–—-]+$", "", r.get("name") or "") or r.get("name")
        if NO_BREED.fullmatch((r.get("breed") or "").strip()):  # "Brak danych", "UNKNOWN"
            r["breed"] = ""

    # ---- spot check: open a few dogs' own pages and photos per source ----
    spot = spot_check(f, current, src_report, set(names))
    own_pages(current, src_report, set(names))
    told = photos.check(current, src_report, set(names), os.path.join(STATE, "photos.tsv"), TODAY, int(os.environ.get("PHOTO_SECONDS") or 600))
    for rep in src_report:
        if rep["id"] in told:
            rep["photos_checked"] = told[rep["id"]]
            if rep.get("ok") and "tier2" in rep and rep["id"] in names:
                rep["tier2"] += told[rep["id"]]["none"]
    print(f"photos: {sum(x['opened'] for x in told.values())} opened, {sum(x['none'] for x in told.values())} animals without a real photo; "
          f"sites that did not let them be opened: {[k for k, v in told.items() if v.get('refused')]}", flush=True)

    # ---- levels: 1 = single dog with photo, 2 = single dog without photo, 3 = organisation ----
    for v in current.values():
        v.setdefault("tier", 1 if v.get("photo") else 2)
    tier2 = {k: v for k, v in current.items() if v["tier"] == 2}
    tier3 = {k: v for k, v in current.items() if v["tier"] == 3}
    current = {k: v for k, v in current.items() if v["tier"] == 1}
    prev = {k: v for k, v in prev.items() if v.get("tier", 1) == 1}

    # ---- reserved or adopted dogs are not listed; they are kept only in the change record (events) ----
    NOT_LISTED = ("reserved", "adopted", "maybe")
    keep_from = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=ADOPTED_KEEP_DAYS)).isoformat()
    marked_before = {k: v for k, v in prev_all.items() if v.get("adopted_on")}  # shown as adopted on earlier days
    went, went_rec = {}, {}  # id -> status / record, for dogs the source now marks as reserved or adopted
    for k in [k for k, v in current.items() if v.get("status") in NOT_LISTED or v.get("adopted_on")]:
        if not current[k].get("adopted_on"):
            went[k] = current[k]["status"]
            went_rec[k] = current[k]
        del current[k]
    prev = {k: v for k, v in prev.items() if v.get("status") not in NOT_LISTED and not v.get("adopted_on")}

    # ---- help list: kept apart; a dog listed for adoption is never also in the help list ----
    help_recs = {k: v for k, v in current.items() if v.get("list") == "help"}
    current = {k: v for k, v in current.items() if v.get("list") != "help"}
    prev = {k: v for k, v in prev.items() if v.get("list") != "help"}
    adopt_keys = set()
    for r in current.values():
        for x in (r.get("link"), r.get("photo")):
            if x:
                adopt_keys.add(x)
        if r.get("name") and r.get("org"):
            adopt_keys.add((r["name"].strip().lower(), r["org"].strip().lower()))
    overlap = 0
    for k in list(help_recs):
        r = help_recs[k]
        if (r.get("link") in adopt_keys or r.get("photo") in adopt_keys
                or (r.get("name") and r.get("org") and (r["name"].strip().lower(), r["org"].strip().lower()) in adopt_keys)):
            del help_recs[k]
            overlap += 1
    if overlap:
        print(f"help list: dropped {overlap} dogs that are also listed for adoption", flush=True)

    left = collections.Counter(r.get("src") for r in list(current.values()) + list(help_recs.values()) if r.get("status") != "adopted")
    for rep in src_report:
        if rep.get("ok"):
            rep["count"] = left[rep["id"]]  # the animals that are really on the lists

    # ---- compare with previous run ----
    # prev = yesterday's adoption list as shown on the page (the "old list")
    ok_sources = {s["id"] for s in src_report if s["ok"] and s.get("complete", True)}
    events = []
    ok_names = {s_["id"] for s_ in src_report if s_["ok"]}
    gone = {}  # source -> old records that left the source's list today
    for k, old in prev.items():
        src = old.get("src")
        judged = src in ok_sources or (src in ok_names and old.get("scope") in complete_scopes.get(src, set()))
        if judged and k not in current and k not in went and k not in aged_out and k not in tier2:
            gone.setdefault(src, []).append(old)
    # sources that can show, for a dog that left, that it was clearly adopted (e.g. its post now says so)
    proof = {}
    for src, recs in gone.items():
        try:
            mod = importlib.import_module(f"scraper.sources.{src}")
            if hasattr(mod, "confirm_adopted"):
                found = mod.confirm_adopted(f, recs)
                proof.update(found)
                print(f"[{src}] {len(recs)} left the list, {len(found)} clearly adopted", flush=True)
        except Exception as e:
            print(f"[{src}] adoption check failed: {type(e).__name__}: {e}", flush=True)
    for k, st in went.items():
        if st == "adopted":
            proof.setdefault(k, "原網站標示已被認養")

    def mark(rec, why):
        rec = dict(rec)
        rec.update({"status": "adopted", "adopted_on": TODAY, "adopted_proof": why, "list": "adopt"})
        rec.pop("stale", None)
        return rec

    marked = {}
    for k, why in proof.items():
        if k in prev:  # 100% clear adoption AND it was on our list: shown with an adopted label for a while
            marked[k] = mark(went_rec.get(k) or prev[k], why)
            events.append({"date": TODAY, "type": "adopted", "proof": why, **slim(prev[k])})
        elif k in went_rec:  # already adopted when first read: hidden, not followed
            events.append({"date": TODAY, "type": "hidden", **slim(went_rec[k])})
    for src, recs in gone.items():
        for old in recs:
            if old["id"] not in marked:
                events.append({"date": TODAY, "type": "left", **slim(old)})  # only disappeared: hidden
    for k, st in went.items():
        if st != "adopted" and k in prev:
            events.append({"date": TODAY, "type": "reserved", **slim(prev[k])})  # reserved / not clear: hidden
    # dogs marked on earlier days stay until their days are up, unless the source lists them again
    for k, v in marked_before.items():
        if v["adopted_on"] >= keep_from and k not in current and k not in marked:
            marked[k] = v
    current.update(marked)
    new_ids = [] if fresh else [k for k in current if k not in prev and k not in marked]

    for k, r in list(current.items()) + list(help_recs.items()) + list(tier2.items()) + list(tier3.items()):
        if k in seen:
            seen[k][1] = TODAY
        else:
            seen[k] = [TODAY, TODAY]
        r["first"] = seen[k][0]
    cutoff = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=120)).isoformat()
    seen = {k: v for k, v in seen.items() if v[1] >= cutoff}

    # the numbers on the page count what the page shows: animals seen today on their source's list. A source that could
    # not be read today, or whose daily spot check failed, is kept in the files but hidden
    hidden = {x["id"] for x in src_report if (x.get("spot_check") or {}).get("passed") is False}

    def shown(r):
        return r.get("src") not in hidden and (r.get("checked") == TODAY or bool(r.get("adopted_on")))

    # ---- write ----
    os.makedirs(os.path.join(DOCS, "c"), exist_ok=True)
    for fn in glob.glob(os.path.join(DOCS, "c", "*.json")):
        os.remove(fn)
    by_cc = {}
    for r in current.values():
        by_cc.setdefault(r["cc"], []).append(r)
    countries = []
    for cc, recs in sorted(by_cc.items(), key=lambda kv: -len(kv[1])):
        recs.sort(key=lambda r: (r.get("status") != "available" and r.get("status") != "listed", r["id"]))
        files = []
        for i in range(0, len(recs), CHUNK):
            fn = f"{cc}-{i // CHUNK}.json"
            with open(os.path.join(DOCS, "c", fn), "w", encoding="utf-8") as fh:
                json.dump(recs[i:i + CHUNK], fh, ensure_ascii=False, separators=(",", ":"))
            files.append(fn)
        st = {}
        for r in recs:
            st[r["status"]] = st.get(r["status"], 0) + 1
        countries.append({"cc": cc, "name": COUNTRY_ZH.get(cc, cc), "count": sum(map(shown, recs)), "status": st, "files": files,
                          "sources": sorted({r["src"] for r in recs})})

    # events: one file per day, plus an index; keep KEEP_EVENT_DAYS days
    ev_dir = os.path.join(DOCS, "events")
    os.makedirs(ev_dir, exist_ok=True)
    day_path = os.path.join(ev_dir, f"{TODAY}.json")
    old_today = []
    if os.path.exists(day_path):
        try:
            old_today = json.load(open(day_path, encoding="utf-8"))
        except Exception:
            old_today = []
    seen_ev, day_events = set(), []
    for e in events + old_today:
        key = (e["type"], e["id"])
        if key not in seen_ev:
            seen_ev.add(key)
            day_events.append(e)
    with open(day_path, "w", encoding="utf-8") as fh:
        json.dump(day_events, fh, ensure_ascii=False, separators=(",", ":"))
    ev_cut = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=KEEP_EVENT_DAYS)).isoformat()
    index = []
    for fn in sorted(glob.glob(os.path.join(ev_dir, "????-??-??.json")), reverse=True):
        d = os.path.basename(fn)[:-5]
        if d < ev_cut:
            os.remove(fn)
            continue
        try:
            evs = json.load(open(fn, encoding="utf-8"))
        except Exception:
            continue
        cnt = {t: 0 for t in ("adopted", "left", "reserved", "hidden")}
        for e in evs:
            cnt[e["type"]] = cnt.get(e["type"], 0) + 1
        index.append({"date": d, "total": len(evs), **cnt})
    with open(os.path.join(ev_dir, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))

    help_list = sorted(help_recs.values(), key=lambda r: (r.get("since") or r.get("first") or ""), reverse=True)
    with open(os.path.join(DOCS, "help.json"), "w", encoding="utf-8") as fh:
        json.dump(help_list, fh, ensure_ascii=False, separators=(",", ":"))
    for fn, recs in (("nophoto.json", tier2), ("orgs.json", tier3)):
        with open(os.path.join(DOCS, fn), "w", encoding="utf-8") as fh:
            json.dump(list(recs.values()), fh, ensure_ascii=False, separators=(",", ":"))
    game = write_game(list(current.values()) + help_list, list(tier2.values()), list(tier3.values()), src_report, spot)

    # the last run that read every source: the page hides the list when this is too old, and the back-up schedule
    # times of the daily job run only when it is not from today (a run of a few sources does not count)
    now_utc = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    full = {"full_run": TODAY, "full_run_at": now_utc}
    if ONLY:
        try:
            old_sum = json.load(open(os.path.join(DOCS, "summary.json"), encoding="utf-8"))
            full = {k: old_sum[k] for k in ("full_run", "full_run_at") if k in old_sum}
        except (OSError, ValueError):
            full = {}
    summary = {
        "updated": now_utc,
        "date": TODAY,
        **full,
        "total": sum(1 for r in current.values() if r.get("status") != "adopted" and shown(r)),  # still waiting
        "adopted_shown": sum(1 for r in current.values() if r.get("status") == "adopted"),
        "help_total": sum(map(shown, help_list)),
        "tier2_total": len(tier2),
        "tier3_total": len(tier3),
        "game": game,
        # of the whole day: a later run of a few sources does not set these numbers back to its own
        "new_today": sum(1 for r in current.values() if r.get("first") == TODAY and shown(r)),
        "events_today": {t: sum(1 for e in day_events if e["type"] == t) for t in ("adopted", "left", "reserved", "hidden")},
        "countries": countries,
        "sources": src_report,
        "requests": f.count,
        "state_version": STATE_VERSION,
    }
    if OTHER:
        summary["kinds"] = write_kinds([r for r in current.values() if r.get("status") != "adopted" and shown(r)] + [r for r in help_list if shown(r)])
    with open(os.path.join(DOCS, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)

    hist_path = os.path.join(DOCS, "history.json")
    try:
        hist = json.load(open(hist_path, encoding="utf-8"))
    except Exception:
        hist = []
    hist = [h for h in hist if h.get("date") != TODAY]
    hist.append({"date": TODAY, "total": summary["total"], "new": summary["new_today"], **summary["events_today"],
                 "by_src": {s_["id"]: s_["count"] for s_ in src_report}})
    hist = sorted(hist, key=lambda h: h["date"])[-400:]
    with open(hist_path, "w", encoding="utf-8") as fh:
        json.dump(hist, fh, ensure_ascii=False, separators=(",", ":"))

    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, "first_seen.tsv"), "w", encoding="utf-8") as fh:
        for k in sorted(seen):
            fh.write(f"{k}\t{seen[k][0]}\t{seen[k][1]}\n")
    print(json.dumps({k: summary[k] for k in ("total", "new_today", "events_today")}, ensure_ascii=False))
    for s_ in src_report:
        print(json.dumps(s_, ensure_ascii=False)[:2000])


SPOT_N = 8
PICTURE_START = (b"\xff\xd8\xff", b"\x89PNG", b"GIF8")  # first bytes of JPEG, PNG and GIF files


def write_kinds(recs):
    """The kinds of animals on the list, the most common first, for the page's choice of kinds; {kind: number}."""
    count = collections.Counter(r.get("kind") or "other" for r in recs)
    rows = [{"kind": k, "group": kinds.KINDS[k][0], "count": n, "names": kinds.names(k)} for k, n in count.most_common()]
    with open(os.path.join(DOCS, "kinds.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    return dict(count.most_common())


def is_picture(g):
    """True when an opened photo address gives a picture. Some sites send pictures with a general file type
    (application/octet-stream); a browser still shows them on a page, so the first bytes of the file decide then."""
    ct = g.headers.get("content-type", "").lower()
    if ct.startswith("image/"):
        return True
    if ct.startswith("text/"):
        return False
    head = next(g.iter_content(16), b"") or b""
    return head.startswith(PICTURE_START) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP") or head[4:8] == b"ftyp"


def own_page_rule(source):
    """A source file's OWN_PAGES: True = every own page is opened every day, False = its own pages are not judged, None = not said."""
    return getattr(importlib.import_module(f"scraper.sources.{source}"), "OWN_PAGES", None)


def spot_check(f, current, src_report, read_now):
    """Open up to SPOT_N random dogs' own pages and photos per source read today. Returns {source: result}."""
    out = {}
    rnd = random.Random(TODAY)
    for rep in src_report:
        if not rep.get("ok") or rep["id"] not in read_now:
            continue
        recs = [r for r in current.values() if r.get("src") == rep["id"] and r.get("checked") == TODAY
                and r.get("tier") != 3 and (r.get("link") or r.get("photo"))]
        sample = rnd.sample(recs, min(SPOT_N, len(recs)))
        pages = page_n = photos = photo_n = 0
        taken = []  # labels on the animals' own pages that say what the list did not: reserved, not for adoption ...
        why = []  # what went wrong with each page or photo that did not open, to find the cause
        # requests without any answer, one after another: after three the site (or the site of its photos) is known not to answer
        silent = silent_photos = 0
        for r in sample:
            if silent >= 3:
                break
            try:
                if r.get("link_kind") == "shelter" or not r.get("link"):
                    raise PermissionError("no page for this dog")  # nothing to open; not counted
                g = f.get(r["link"], timeout=40, retries=0 if silent else 1)
                page_n += 1
                silent = 0
                if g.status_code == 200 and not ownpage.to_front_page(r["link"], g.url):
                    pages += 1
                    ask = r["status"] in ("listed", "available") and r.get("list") != "help" and own_page_rule(rep["id"]) is not False
                    says = ownpage.read(g, r["link"], r.get("name")) if ask else ""
                    if says:
                        r["status"] = "reserved"
                        taken.append(says[:80])
                else:
                    why.append(f"page {g.status_code}" + (" front page" if g.status_code == 200 else ""))
                    if g.status_code in (200, 404, 410) and r["status"] in ("listed", "available"):
                        r["status"] = "reserved"  # its own page does not exist any more
            except PermissionError:
                pass  # the site asks programs not to open this page; not counted
            except Exception as e:
                page_n += 1
                silent += 1
                why.append(f"page {type(e).__name__}")
            if r.get("photo") and silent_photos < 3:
                photo_n += 1
                try:  # a photo is opened the way a browser shows it on a page
                    g = f.get(r["photo"], timeout=40, retries=0 if silent_photos else 1, stream=True, check_robots=False)
                    silent = silent_photos = 0
                    if g.status_code == 200 and is_picture(g):
                        photos += 1
                    else:
                        why.append(f"photo {g.status_code} {g.headers.get('content-type', '-')[:30]}")
                    g.close()
                except Exception as e:
                    silent, silent_photos = silent + 1, silent_photos + 1
                    why.append(f"photo {type(e).__name__}")
        res = {"pages": f"{pages}/{page_n}", "photos": f"{photos}/{photo_n}",
               "passed": (page_n == 0 or pages >= 0.75 * page_n) and (photo_n == 0 or photos >= 0.75 * photo_n)}
        if why:
            res["why"] = why[:8]
        if taken:
            res["says_not_offered"] = taken
        rep["spot_check"] = res
        out[rep["id"]] = res
        print(f"[spot check] {rep['id']}: pages {res['pages']}, photos {res['photos']}", flush=True)
    return out


OWN_MAX = 700  # the most own pages of one source that are opened in a day


def own_pages(current, src_report, read_now):
    """Some shelters write "reserved" or "not for adoption" only on the animal's own page. For those sources every animal's
    page is opened, every day: the ones marked OWN_PAGES = True, and the ones where such a label was found in the last
    30 days (the daily spot check opens a few pages of every source, so a new case shows up by itself). An animal whose page
    says that it is not offered, does not exist or cannot be read is taken off the list."""
    try:
        with open(os.path.join(DOCS, "summary.json"), encoding="utf-8") as fh:
            before = {x["id"]: x.get("label_on_own_page") or "" for x in json.load(fh)["sources"]}
    except Exception:
        before = {}
    recent = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=30)).isoformat()
    reps, sure = {}, set()
    for rep in src_report:
        if not rep.get("ok") or rep["id"] not in read_now:
            continue
        if (rep.get("spot_check") or {}).get("says_not_offered"):
            rep["label_on_own_page"] = TODAY
        elif before.get(rep["id"], "") >= recent:
            rep["label_on_own_page"] = before[rep["id"]]
        if own_page_rule(rep["id"]):
            sure.add(rep["id"])
        elif not rep.get("label_on_own_page"):
            continue
        reps[rep["id"]] = rep
    rows = {}
    for k, r in current.items():
        if (r.get("src") in reps and r.get("checked") == TODAY and r.get("status") in ("listed", "available") and r.get("tier") != 3
                and r.get("list") != "help" and r.get("link") and r.get("link_kind") != "shelter"):
            rows.setdefault(r["src"], []).append((k, r.get("name") or "", r["link"]))
    for sid in [sid for sid, v in rows.items() if len(v) > OWN_MAX]:  # a posting site with thousands of animals: only the daily sample
        print(f"[own pages] {sid}: {len(rows.pop(sid))} animals, too many to open every day", flush=True)
    if not rows:
        return
    t0, found = time.time(), ownpage.open_pages([x for v in rows.values() for x in v])
    for sid, part in rows.items():
        says = {k: found.get(k) for k, _, _ in part}
        labels = collections.Counter(v[:60] for v in says.values() if v and v != "page gone")
        unread = [k for k, v in says.items() if v is None]
        # a page that could not be read: the animal is hidden today where such labels are common, else it stays
        hide_unread = sid in sure or sum(labels.values()) >= 0.05 * len(part)
        for k, v in says.items():
            if v or (v is None and hide_unread):
                current[k]["status"] = "reserved"
        if labels:
            reps[sid]["label_on_own_page"] = TODAY
        reps[sid]["own_pages"] = {"opened": len(part) - len(unread), "say_not_offered": sum(labels.values()),
                                  "page_gone": sum(v == "page gone" for v in says.values()), "not_read": len(unread),
                                  "labels": dict(labels.most_common(8))}
        print(f"[own pages] {sid}: {reps[sid]['own_pages']}", flush=True)
    print(f"own pages: {sum(map(len, rows.values()))} asked in {time.time() - t0:.0f}s", flush=True)


GAME_FIELDS = ("id", "tier", "list", "cc", "name", "photo", "link", "link_kind", "ref", "contact", "org", "place",
               "sex", "sex_code", "neutered", "age", "age_months", "stage", "breed", "breed_std", "mix", "color", "size",
               "status", "need", "note", "since", "first", "checked", "src", "adopted_on", "adopted_proof",
               "intake", "found", "story", "name_placeholder", "name_text", "photos", "updated")
if OTHER:
    GAME_FIELDS += ("kind",)
SCHEMA = 2  # raise when a field of the data files for other programs changes meaning or is removed
FIELD_NOTES = {
    "sex": "原網站寫的性別（中文）", "sex_code": "M 公 / F 母；不知道就不給",
    "neutered": "true 已結紮 / false 未結紮；原網站沒寫就不給",
    "age": "原網站寫的年紀（統一成 2歲3個月、約3歲、成犬、幼犬 這類寫法；原網站寫生日時換算成讀取當天的歲數）",
    "age_months": "知道歲數時的月數（約幾歲就照幾歲算）",
    "stage": "puppy 未滿 1 歲 / adult 1 到 7 歲 / senior 7 歲以上（全國動物收容管理系統的年齡分級）；原網站只寫幼犬、成犬、老犬時照它",
    "breed": "原網站寫的品種", "breed_std": "品種的標準英文名（對照表找得到才給）",
    "mix": "true 混種 / false 標示為單一品種；看不出來就不給",
    "color": "原網站寫的毛色原文", "size": "S / M / L / XL，原網站有寫才給",
    "link_kind": "page：link 是這隻狗自己的頁面；shelter：找不到牠自己的頁面，用 ref 與 contact 向收容所查詢",
    "photo": "照片網址（原網站的第一張）",
    "photos": "原網站有多張照片時的網址清單，照原網站的順序，第一張等於 photo；目前的來源都只在列表給一張，所以還沒有資料",
    "traits": "個性數值：名冊不提供（留給使用的人自己填）",
    "updated": "原網站這筆資料最後一次異動的日期（農業部 animal_update 或照片異動日，取較新的）；超過一年沒異動的狗不列入",
    "intake": "入所日期（農業部 animal_createtime，與全國動物收容管理系統頁面上的入所日期相同）",
    "found": "尋獲地（農業部），只留到路名或地區；門牌、人名、電話已移除",
    "story": "原網站對這隻狗的介紹原文，多段用換行分開（農業部的資料備註與其他說明，政府資料開放授權，使用時註明資料來源）；電話已移除",
    "name_placeholder": "true：原網站沒有名字欄位，name 是毛色＋品種拼成的",
    "name_text": "從介紹原文找到的名字（「我叫…」「牠叫…」這類寫法）；找不到就不給",
    "adopted_on": "（adopted.json）確認被認養的日期", "adopted_proof": "（adopted.json）確認的依據，例如原網站的標示",
}
if OTHER:
    FIELD_NOTES["kind"] = "動物的種類（rabbit 兔子、guinea_pig 天竺鼠、parrot 鸚鵡、turtle 龜、horse 馬…，全部的代號與各語言名稱在 data/kinds.json）；看不出來時是 other"
    FIELD_NOTES["stage"] = "幼年 young / 成年 adult / 老年 senior；原網站只寫幼年、成年、老年時照它，寫歲數的不推算（各種動物的壽命不同）"
    FIELD_NOTES["breed_std"] = "種類的標準英文名（原網站只寫種類時才給）"
    FIELD_NOTES["breed"] = "原網站寫的品種或種類"
STAGE = {"幼年": "young", "成年": "adult", "老年": "senior", "年輕": "adult",
         "幼貓": "kitten", "成貓": "adult", "老貓": "senior", "幼犬": "puppy", "青年犬": "adult", "成犬": "adult", "老犬": "senior"}


def age_months(text):
    """Months from an age written like 2歲3個月, 約3歲, 5個月, 1 年 2 週, 3 週 4 日; None when unknown."""
    t = re.sub(r"\s+", "", text or "")
    m = re.fullmatch(r"約?(?:(\d+)歲)?(?:(\d+)個月)?", t)
    if m and (m.group(1) or m.group(2)):
        return int(m.group(1) or 0) * 12 + int(m.group(2) or 0)
    m = re.fullmatch(r"(?:(\d+)年)?(?:(\d+)週)?(?:(\d+)日)?", t)
    if m and any(m.groups()):
        days = int(m.group(1) or 0) * 365 + int(m.group(2) or 0) * 7 + int(m.group(3) or 0)
        return int(days / 30.44)
    return None


def derived(r):
    """Fields worked out from what the source wrote, so programs reading the files do not have to guess."""
    out = {}
    sex = r.get("sex") or ""
    if sex.startswith("公"):
        out["sex_code"] = "M"
    elif sex.startswith("母"):
        out["sex_code"] = "F"
    if r.get("neutered") is None and "已結紮" in sex:
        out["neutered"] = True
    months = age_months(r.get("age"))
    if months is not None:
        out["age_months"] = months
    stage = STAGE.get((r.get("age") or "").strip())
    if not stage and months is not None and not OTHER:
        stage = pick("puppy", "kitten") if months < 12 else ("adult" if months < 84 else "senior")
    if stage:
        out["stage"] = stage
    std, mix = breed_info(r.get("breed"))
    if std:
        out["breed_std"] = std
    if mix is not None and not (OTHER and std):  # for the other animals the table holds kinds, not breeds
        out["mix"] = mix
    return out


SAMPLE_N = 1000


def write_game(tier1, tier2, tier3, src_report, spot):
    """Files for other programs (the game): only records confirmed valid. Rules are written into manifest.json."""
    gdir = os.path.join(DOCS, "game")
    for fn in glob.glob(os.path.join(gdir, "**", "*.json"), recursive=True):
        os.remove(fn)
    yesterday = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=1)).isoformat()
    bad_src = {k for k, v in spot.items() if not v["passed"]}
    for rep in src_report:
        if rep["id"] in spot:
            continue
        old = (rep.get("spot_check") or {})
        if old and not old.get("passed", True):
            bad_src.add(rep["id"])

    def valid(r):
        return (r.get("checked", "") == TODAY and r.get("status") not in ("adopted", "maybe", "reserved")
                and r.get("src") not in bad_src)

    def slim_g(r):
        r = {**r, **derived(r)}
        return {k: r[k] for k in GAME_FIELDS if r.get(k) not in (None, "")}

    manifest = {"schema": SCHEMA, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "date": TODAY,
                "rules": [zh(x) for x in [
                    "每一筆都是程式在今天，於原網站目前的名單上實際看到的",
                    "原網站標示已被認養、已預訂、已結案、已過世、已送出的不列入",
                    pick("個人刊登平台與募款平台（ジモティー、Rescue Me、CUDDLY）只收刊登 180 天內的；台灣流浪動物救援協會只收 365 天內的個案",
                         "個人刊登平台與募款平台（Rescue Me、CUDDLY）只收刊登 180 天內的",
                         "個人刊登平台（Rescue Me）只收刊登 180 天內的"),
                    "農業部資料：這隻狗的資料或照片一年內沒有任何異動就不列入（欄位 updated）",
                    "只用狗的原網站；只轉載別的網站內容的彙整網站不用",
                    "每個來源每天隨機打開 8 隻狗的原始頁面與照片，打不開超過四分之一，該來源當天整批不列入",
                    "link_kind 為 shelter 時，找不到這隻狗自己的頁面，請用 ref（收容編號）與 contact 向收容所查詢",
                    "被認養的狗不在 t1、t2；之前在名單上、之後原網站明確標示被認養的，另外放在 adopted.json（用 id 對照）；只是從原網站消失的不放",
                ]],
                "levels": {k: zh(v) for k, v in {"1": "單隻狗＋照片", "2": "單隻狗、沒有照片（只放在這裡，名冊網頁不顯示）",
                                                 "3": "組織（沒有單隻狗的資料）"}.items()},
                "fields": {k: zh(v).replace("puppy", pick("puppy", "kitten", "puppy")) for k, v in FIELD_NOTES.items()},
                "excluded_sources_today": sorted(bad_src), "files": {}}
    if CAT:
        manifest["species"] = "cat"
    if OTHER:
        manifest["species"] = "other"
        manifest["kinds"] = {k: v[1][0] for k, v in kinds.KINDS.items()}
    sample_pool = {}
    for tier, recs in (("1", tier1), ("2", tier2)):
        by_cc = {}
        for r in recs:
            if valid(r):
                by_cc.setdefault(r.get("cc") or "XX", []).append(slim_g(r))
        files = {}
        os.makedirs(os.path.join(gdir, f"t{tier}"), exist_ok=True)
        for cc, rows in sorted(by_cc.items()):
            rows.sort(key=lambda r: r["id"])
            if tier == "1":
                sample_pool[cc] = [x for x in rows if x.get("list") != "help"]
            for i in range(0, len(rows), 5000):
                fn = f"t{tier}/{cc}-{i // 5000}.json"
                with open(os.path.join(gdir, fn), "w", encoding="utf-8") as fh:
                    json.dump(rows[i:i + 5000], fh, ensure_ascii=False, separators=(",", ":"))
                files.setdefault(cc, {"count": 0, "files": []})
                files[cc]["count"] += len(rows[i:i + 5000])
                files[cc]["files"].append(fn)
        manifest["files"][f"level{tier}"] = {"count": sum(v["count"] for v in files.values()), "by_country": files}
    # a small fixed sample of the day: up to 1,000 level-1 adoptable dogs, every country included
    total = sum(len(v) for v in sample_pool.values()) or 1
    rnd = random.Random("sample-" + TODAY)
    floor = {cc: min(5, len(rows)) for cc, rows in sample_pool.items()}  # every country keeps up to 5
    quota = {cc: max(floor[cc], SAMPLE_N * len(rows) // total) for cc, rows in sample_pool.items()}
    while sum(quota.values()) > SAMPLE_N:  # take the excess from the biggest countries
        cc = max((c for c in quota if quota[c] > floor[c]), key=lambda c: quota[c], default=None)
        if cc is None:
            break
        quota[cc] -= 1
    sample = []
    for cc, rows in sorted(sample_pool.items()):
        sample += rnd.sample(rows, min(quota[cc], len(rows)))
    sample.sort(key=lambda r: r["id"])
    with open(os.path.join(gdir, "sample.json"), "w", encoding="utf-8") as fh:
        json.dump(sample, fh, ensure_ascii=False, separators=(",", ":"))
    manifest["files"]["sample"] = {"count": len(sample), "files": ["sample.json"],
                                   "note": zh("每天固定抽出的第 1 級認養區狗，最多 1,000 隻，每個國家都有")}
    # dogs that were on the list and were then clearly adopted, kept for ADOPTED_KEEP_DAYS days (for follow-up)
    adopted = sorted((slim_g(r) for r in tier1 if r.get("adopted_on")), key=lambda r: (r["adopted_on"], r["id"]), reverse=True)
    with open(os.path.join(gdir, "adopted.json"), "w", encoding="utf-8") as fh:
        json.dump(adopted, fh, ensure_ascii=False, separators=(",", ":"))
    manifest["files"]["adopted"] = {"count": len(adopted), "files": ["adopted.json"],
                                    "note": zh(f"之前在名單上、之後原網站明確標示被認養的狗，保留 {ADOPTED_KEEP_DAYS} 天")}
    orgs = [slim_g(r) for r in tier3 if valid(r)]
    with open(os.path.join(gdir, "t3.json"), "w", encoding="utf-8") as fh:
        json.dump(orgs, fh, ensure_ascii=False, separators=(",", ":"))
    manifest["files"]["level3"] = {"count": len(orgs), "files": ["t3.json"]}
    with open(os.path.join(gdir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    return {k: v["count"] for k, v in manifest["files"].items()} | {"excluded_sources": sorted(bad_src)}


def slim(r):
    return {k: r.get(k, "") for k in ("id", "cc", "name", "photo", "thumb", "link", "org", "place", "src")}


if __name__ == "__main__":
    main()
