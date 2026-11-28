"""Daily run: fetch every source, compare with the previous run, write site data.

Everything is written under SITE_DIR (default: ./site), which the workflow publishes as the web page
and also keeps in the 'state' branch so the next run can compare with it:
  data/summary.json            totals, per-country and per-source counts, run time
  data/c/<CC>-<n>.json         dog records per country, in chunks
  data/events.json             recent changes: adopted / left the list / reserved
  data/history.json            one line per day: totals and changes
  data/help.json               help list: sick / injured / disabled dogs needing support (never also in the adoption list)
  state/first_seen.tsv         id -> first and last day seen
"""
import datetime as dt
import glob
import importlib
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper.common import Fetcher  # noqa: E402
from scraper.countries import COUNTRY_ZH  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.abspath(os.environ.get("SITE_DIR") or os.path.join(ROOT, "site"))
DOCS = os.path.join(SITE, "data")
STATE = os.path.join(SITE, "state")
CHUNK = 2000
KEEP_EVENT_DAYS = 60
STATE_VERSION = 2  # raise when record ids change; the next run then starts fresh (no change events)
SOURCES = ["taiwan_moa", "meetpets", "spca_tw", "cawia", "doghome", "thara", "artt", "montgomery", "rescueme", "jmty",
           "soidog", "battersea", "cuddly", "tailharbor"]
ONLY = [s for s in os.environ.get("ONLY_SOURCES", "").split(",") if s]

TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()  # Taipei date


def load_prev():
    prev = {}
    for fn in glob.glob(os.path.join(DOCS, "c", "*.json")) + [os.path.join(DOCS, "help.json")]:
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


def main():
    prev = load_prev()
    seen = load_seen()
    try:
        prev_version = json.load(open(os.path.join(DOCS, "summary.json"), encoding="utf-8")).get("state_version", 1)
    except Exception:
        prev_version = None
    fresh = prev_version != STATE_VERSION
    prev_all = prev  # used to keep a failed source's records and the sources not read in this run
    if fresh:
        print(f"state version {prev_version} -> {STATE_VERSION}: starting fresh, no change events this run", flush=True)
        prev = {}
    f = Fetcher(delay=1.0)
    current, src_report, complete_scopes = {}, [], {}
    names = ONLY or SOURCES
    for name in names:
        t0 = time.time()
        mod = None
        try:
            mod = importlib.import_module(f"scraper.sources.{name}")
            recs = mod.fetch(f)
            ok_recs, ids = [], set()
            kind = getattr(mod, "LIST", "adopt")
            for r in recs:
                if not r.get("photo") or r["id"] in ids:
                    continue  # the roster only lists dogs with a photo
                ids.add(r["id"])
                r["src"] = name
                if kind == "help" or r.get("list") == "help":
                    r["list"] = "help"
                ok_recs.append(r)
            before = sum(1 for v in prev.values() if v.get("src") == name)
            if not fresh and before >= 50 and len(ok_recs) < before * 0.5:
                raise RuntimeError(f"count fell from {before} to {len(ok_recs)}; treated as a failed read")
            for r in ok_recs:
                current[r["id"]] = r
            n_help = sum(1 for r in ok_recs if r.get("list") == "help")
            kind = "help" if n_help == len(ok_recs) and ok_recs else ("both" if n_help else kind)
            rep = {"id": name, "name": mod.NAME, "url": mod.URL, "ok": True, "list": kind, "help_count": n_help,
                   "complete": bool(getattr(mod, "COMPLETE", True)), "count": len(ok_recs),
                   "seconds": round(time.time() - t0)}
            scopes = getattr(mod, "COMPLETE_SCOPES", None)
            if scopes:
                complete_scopes[name] = set(scopes)
            extra = getattr(mod, "EXTRA", None)
            if extra:
                rep["extra"] = json.loads(json.dumps(extra, default=str))
            src_report.append(rep)
            print(f"[{name}] {len(ok_recs)} dogs in {time.time()-t0:.0f}s complete={rep['complete']}", flush=True)
        except Exception as e:
            traceback.print_exc()
            # keep the previous records of a failed source, so they do not count as 'left'
            kept = {k: v for k, v in prev_all.items() if v.get("src") == name}
            for k, v in kept.items():
                v = dict(v)
                v["stale"] = True
                current[k] = v
            src_report.append({"id": name, "name": getattr(mod, "NAME", name), "url": getattr(mod, "URL", ""),
                               "list": getattr(mod, "LIST", "adopt"), "ok": False, "count": len(kept), "error": f"{type(e).__name__}: {str(e)[:300]}",
                               "seconds": round(time.time() - t0)})
            print(f"[{name}] FAILED, kept {len(kept)} from previous run: {e}", flush=True)

    # sources not read in this run (ONLY_SOURCES set): keep their records as they are
    read_now = set(names)
    carried = 0
    for k, v in prev_all.items():
        if v.get("src") not in read_now and k not in current:
            current[k] = v
            carried += 1
    if carried:
        print(f"kept {carried} records of sources not read in this run", flush=True)
        old_rep = {}
        try:
            old_rep = {x["id"]: x for x in json.load(open(os.path.join(DOCS, "summary.json"), encoding="utf-8"))["sources"]}
        except Exception:
            pass
        for sid in sorted({v.get("src") for v in prev_all.values()} - read_now):
            if sid in old_rep:
                src_report.append(old_rep[sid])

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

    # ---- compare with previous run ----
    ok_sources = {s["id"] for s in src_report if s["ok"] and s.get("complete", True)}
    events = []
    ok_names = {s_["id"] for s_ in src_report if s_["ok"]}
    for k, old in prev.items():
        src = old.get("src")
        judged = src in ok_sources or (src in ok_names and old.get("scope") in complete_scopes.get(src, set()))
        if judged and k not in current:
            ev = "adopted" if old.get("status") == "adopted" else "left"
            events.append({"date": TODAY, "type": ev, **slim(old)})
    for k, new in current.items():
        old = prev.get(k)
        if new.get("stale"):
            continue
        if old and old.get("status") != new.get("status") and new.get("status") in ("adopted", "reserved"):
            events.append({"date": TODAY, "type": new["status"], **slim(new)})
    new_ids = [] if fresh else [k for k in current if k not in prev]

    for k, r in list(current.items()) + list(help_recs.items()):
        if k in seen:
            seen[k][1] = TODAY
        else:
            seen[k] = [TODAY, TODAY]
        r["first"] = seen[k][0]
    cutoff = (dt.date.fromisoformat(TODAY) - dt.timedelta(days=120)).isoformat()
    seen = {k: v for k, v in seen.items() if v[1] >= cutoff}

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
        countries.append({"cc": cc, "name": COUNTRY_ZH.get(cc, cc), "count": len(recs), "status": st, "files": files,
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
        cnt = {t: 0 for t in ("adopted", "left", "reserved")}
        for e in evs:
            cnt[e["type"]] = cnt.get(e["type"], 0) + 1
        index.append({"date": d, "total": len(evs), **cnt})
    with open(os.path.join(ev_dir, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))

    help_list = sorted(help_recs.values(), key=lambda r: (r.get("since") or r.get("first") or ""), reverse=True)
    with open(os.path.join(DOCS, "help.json"), "w", encoding="utf-8") as fh:
        json.dump(help_list, fh, ensure_ascii=False, separators=(",", ":"))

    summary = {
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "date": TODAY,
        "total": len(current),
        "help_total": len(help_list),
        "new_today": len(new_ids),
        "events_today": {t: sum(1 for e in events if e["type"] == t) for t in ("adopted", "left", "reserved")},
        "countries": countries,
        "sources": src_report,
        "requests": f.count,
        "state_version": STATE_VERSION,
    }
    with open(os.path.join(DOCS, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)

    hist_path = os.path.join(DOCS, "history.json")
    try:
        hist = json.load(open(hist_path, encoding="utf-8"))
    except Exception:
        hist = []
    hist = [h for h in hist if h.get("date") != TODAY]
    hist.append({"date": TODAY, "total": len(current), "new": len(new_ids), **summary["events_today"],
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


def slim(r):
    return {k: r.get(k, "") for k in ("id", "cc", "name", "photo", "thumb", "link", "org", "place", "src")}


if __name__ == "__main__":
    main()
