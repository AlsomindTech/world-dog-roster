"""Run on a computer in Taiwan, every day before 04:17 Taipei time.

Downloads the Ministry of Agriculture open data "動物認領養" (https://data.gov.tw/dataset/85903), the same file
the daily run reads, and sends it unchanged to the tw-feed branch of AlsomindTech/world-dog-roster.
Why: since 2026-12-10 data.moa.gov.tw does not answer computers outside Taiwan, so GitHub cannot read it.
The daily run still tries the ministry's site first and uses this copy only when the site does not answer and the
copy is less than 30 hours old.

Needs: Python 3 (no extra packages) and git, with a git login on this computer that may push to the repository.
    python3 tw_feed_upload.py                 work folder ~/world-dog-roster-tw-feed
    python3 tw_feed_upload.py D:\\tw-feed      another work folder
Set TW_FEED_REMOTE to push somewhere else (for example the repository's SSH address).
The branch always holds one commit: the latest download.
"""
import datetime as dt
import gzip
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import traceback
import urllib.request

API = "https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL"
REMOTE = os.environ.get("TW_FEED_REMOTE", "https://github.com/AlsomindTech/world-dog-roster.git")
GIT = os.environ.get("TW_FEED_GIT") or shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # on Windows, run git without opening a console window
BRANCH = "tw-feed"
README = """# tw-feed

Ministry of Agriculture open data "動物認領養" (https://data.gov.tw/dataset/85903, Open Government Data License),
downloaded unchanged on a computer in Taiwan by scraper/tw_feed_upload.py, because data.moa.gov.tw does not answer
computers outside Taiwan. moa.json.gz holds downloaded_at (UTC), source, count and rows.
"""


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "world-dog-roster tw-feed (daily, once)"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(30)


def download():
    rows = []
    for page in range(60):
        batch = get(f"{API}&$top=1000&$skip={page * 1000}")
        if not batch:
            break
        if rows and batch[0] == rows[0]:
            break  # paging ignored by the server
        rows.extend(batch)
        if len(batch) < 1000:
            break
        time.sleep(1)
    return rows


def remove_tree(path):
    def writable(func, p, _):
        os.chmod(p, stat.S_IWRITE)  # git keeps some files read-only on Windows
        func(p)
    if os.path.isdir(path):
        shutil.rmtree(path, onerror=writable)


def git(work, *args):
    subprocess.run([GIT, "-c", "user.name=tw-feed", "-c", "user.email=tw-feed@users.noreply.github.com", *args],
                   cwd=work, check=True, creationflags=NO_WINDOW)


def send(work):
    rows = download()
    dogs = sum(1 for x in rows if isinstance(x, dict) and x.get("animal_kind") == "狗")
    if len(rows) < 100 or dogs == 0:
        raise SystemExit(f"only {len(rows)} rows ({dogs} dogs) downloaded; nothing sent")
    os.makedirs(work, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with gzip.open(os.path.join(work, "moa.json.gz"), "wt", encoding="utf-8") as fh:
        json.dump({"downloaded_at": now, "source": API, "count": len(rows), "rows": rows}, fh, ensure_ascii=False)
    with open(os.path.join(work, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(README)
    remove_tree(os.path.join(work, ".git"))
    git(work, "init", "-q", "-b", BRANCH)
    git(work, "add", "moa.json.gz", "README.md")
    git(work, "commit", "-qm", f"Taiwan open data downloaded {now} ({len(rows)} rows, {dogs} dogs)")
    git(work, "push", "-qf", REMOTE, f"{BRANCH}:{BRANCH}")
    return f"sent {len(rows)} rows ({dogs} dogs), downloaded {now}"


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "world-dog-roster-tw-feed")
    os.makedirs(work, exist_ok=True)
    log = os.path.join(work, "last_run.txt")  # when run by the daily schedule there is no window, so the result goes here
    started = dt.datetime.now().isoformat(timespec="seconds")
    try:
        msg = send(work)
    except BaseException as e:
        with open(log, "w", encoding="utf-8") as fh:
            fh.write(f"{started} FAILED\n{traceback.format_exc()}")
        if sys.stdout:
            print(f"FAILED: {e}")
        sys.exit(1)
    with open(log, "w", encoding="utf-8") as fh:
        fh.write(f"{started} OK {msg}\n")
    if sys.stdout:
        print(msg)


if __name__ == "__main__":
    main()
