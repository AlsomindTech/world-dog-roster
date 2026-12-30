"""Shared HTTP helpers: one polite session, robots.txt checks, per-host delay, retries."""
import hashlib
import os
import pickle
import re
import time
import urllib.robotparser
from urllib.parse import urlparse

import requests

UA = "world-dog-roster/1.0 (+https://github.com/AlsomindTech/world-dog-roster; daily adoption listing index)"


class Fetcher:
    def __init__(self, delay=1.0, timeout=40):
        self.s = requests.Session()
        self.s.headers.update({
            "User-Agent": UA,
            "Accept-Language": "en;q=0.9,zh-TW;q=0.8,ja;q=0.7",
        })
        self.delay = delay
        self.timeout = timeout
        self.last = {}
        self.page = None
        self.robots = {}
        self.robots_status = {}
        self.rules = {}  # base -> [(allow, pattern)] for our group, read the RFC 9309 way
        self.host_delay = {}  # host -> minimum seconds between requests, for sites that ask for more
        self.count = 0
        # Pages that hold both dogs and cats are asked from the website once a day: the dog run keeps them in this
        # folder and the cat run of the same job, right after it, reads them from there.
        self.shared_dir = os.environ.get("SHARED_PAGES") or ""
        self.share = False  # set by run.py while a source marked SHARED is read

    def _shared_file(self, url):
        return os.path.join(self.shared_dir, hashlib.sha256(url.encode()).hexdigest() + ".pickle")

    def _robots(self, url):
        p = urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            status = None
            try:
                r = self.s.get(base + "/robots.txt", timeout=20)
                status = r.status_code
                self.robots_status[base] = status
                if status in (401, 403):
                    rp.disallow_all = True
                    self.rules[base] = [(False, "/")]
                elif status >= 400:
                    rp.parse([])
                else:
                    rp.parse(r.text.splitlines())
                    self.rules[base] = parse_rules(r.text)
            except Exception:
                rp.parse([])
            self.robots[base] = rp
        return self.robots[base]

    def allowed(self, url):
        """RFC 9309: the rule with the longest matching path wins; on a tie, allow wins. (Python's own
        robotparser takes the first rule in file order, which blocks pages a site explicitly allows.)"""
        self._robots(url)
        p = urlparse(url)
        rules = self.rules.get(f"{p.scheme}://{p.netloc}", [])
        path = (p.path or "/") + (f"?{p.query}" if p.query else "")
        best = None  # (length, allow)
        for allow, pat in rules:
            if _match(pat, path):
                key = (len(pat), allow)
                if best is None or key > best:
                    best = key
        return True if best is None else best[1]

    def crawl_delay(self, url):
        try:
            d = self._robots(url).crawl_delay(UA)
        except Exception:
            d = None
        return max(self.delay, float(d or 0), self.host_delay.get(urlparse(url).netloc, 0))

    def get(self, url, check_robots=True, retries=2, **kw):
        if check_robots and not self.allowed(url):
            p = urlparse(url)
            st = self.robots_status.get(f"{p.scheme}://{p.netloc}")
            if st in (401, 403):
                raise PermissionError(f"site refused this runner (robots.txt answered {st}); will retry next run")
            raise PermissionError(f"robots.txt disallows {url}")
        share = self.share and self.shared_dir and not kw.get("stream")
        if share:
            try:
                fn = self._shared_file(url)
                if time.time() - os.path.getmtime(fn) < 6 * 3600:
                    with open(fn, "rb") as fh:  # written by this same job on this same machine
                        return pickle.load(fh)
            except OSError:
                pass
        host = urlparse(url).netloc
        wait = self.crawl_delay(url) - (time.time() - self.last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        err = None
        timeout = kw.pop("timeout", self.timeout)
        for i in range(retries + 1):
            try:
                r = self.s.get(url, timeout=timeout, **kw)
                self.last[host] = time.time()
                self.count += 1
                if r.status_code in (429, 500, 502, 503, 504) and i < retries:
                    time.sleep(10 * (i + 1))
                    continue
                if not kw.get("stream") and "charset" not in (r.headers.get("content-type") or "").lower() and b"utf-8" in r.content[:3000].lower():
                    r.encoding = "utf-8"  # the server does not say it, the page does
                if r.status_code == 200 and not kw.get("stream"):
                    self.page = r  # the last page read: a list that shows no animal may say so in words (run.py)
                if share and r.status_code == 200:
                    os.makedirs(self.shared_dir, exist_ok=True)
                    with open(self._shared_file(url), "wb") as fh:
                        pickle.dump(r, fh)
                return r
            except requests.RequestException as e:
                err = e
                time.sleep(5 * (i + 1))
        raise err


    def post(self, url, data=None, json=None, timeout=60):
        """Sends a page's own form or list request (the "next page" button of some sites is one), with the same rules and pauses as get()."""
        if not self.allowed(url):
            raise PermissionError(f"robots.txt disallows {url}")
        host = urlparse(url).netloc
        wait = self.crawl_delay(url) - (time.time() - self.last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        r = self.s.post(url, data=data, json=json, timeout=timeout)
        self.last[host] = time.time()
        self.count += 1
        if "charset" not in (r.headers.get("content-type") or "").lower() and b"utf-8" in r.content[:3000].lower():
            r.encoding = "utf-8"
        return r


def clean(s):
    if s is None:
        return ""
    return " ".join(str(s).split())


def img_url(img, base):
    """Best real image address of an <img> (handles lazy-loading attributes)."""
    from urllib.parse import urljoin
    for attr in ("data-src", "data-original", "data-lazy-src", "data-lazy", "src"):
        v = (img.get(attr) or "").strip()
        if v and not v.startswith("data:"):
            return urljoin(base, v)
    for attr in ("data-srcset", "srcset"):
        v = (img.get(attr) or "").strip()
        if v:
            first = v.split(",")[0].strip().split(" ")[0]
            if first and not first.startswith("data:"):
                return urljoin(base, first)
    return ""


GENERIC = __import__("re").compile(
    r"^(learn more|read more|more info|more|view|view profile|view details|details|see more|find out more|"
    r"adopt me|meet me|click here|reserved|new)$", __import__("re").I)


ALONE = 1200


def cards(html_text, base, href_re, max_up=5, stop_at=""):
    """Find listing cards: links whose address matches href_re, each with its nearest picture.

    With one card on the page there is no next card to stop at, so then the block does not grow over more than ALONE
    characters of text (the menu or the introduction of the site).
    stop_at: a CSS selector for things that are not part of a card (the page's search fields); a card's block never grows
    over them. Used for the short lists of other animals.

    Returns {link: {"link", "img", "text", "title", "node"}} in page order.
    """
    import re
    from urllib.parse import urljoin
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_text, "lxml")
    rx = re.compile(href_re)
    found = {}
    alone = len({x for x in (urljoin(base, a["href"].strip()).split("#")[0] for a in soup.find_all("a", href=True)) if rx.search(x)}) == 1
    for a in soup.find_all("a", href=True):
        link = urljoin(base, a["href"].strip()).split("#")[0]
        if not rx.search(link):
            continue
        c = found.setdefault(link, {"link": link, "img": "", "text": "", "title": "", "node": None, "anchors": []})
        t = clean(a.get_text(" "))
        c["anchors"].append([clean(x) for x in a.stripped_strings])
        if len(t) > len(c["title"]) and len(t) < 200 and not GENERIC.match(t):
            c["title"] = t
        if not c["img"]:
            im = a.find("img")
            if im is not None:
                c["img"] = img_url(im, base)
        # card container: climb until the block holds a picture, but stop before it holds other cards
        node, up = a, 0
        while node.parent is not None and up < max_up:
            parent = node.parent
            links = {urljoin(base, x["href"].strip()).split("#")[0] for x in parent.find_all("a", href=True)}
            if len({l for l in links if rx.search(l)}) > 1 or (stop_at and parent.select_one(stop_at)):
                break
            if alone and len(clean(parent.get_text(" "))) > ALONE:
                break
            node, up = parent, up + 1
        if c["node"] is None or len(str(node)) > len(str(c["node"])):
            c["node"] = node
    for c in found.values():
        if c["node"] is not None:
            if not c["img"]:
                im = c["node"].find("img")
                if im is not None:
                    c["img"] = img_url(im, base)
            c["text"] = clean(c["node"].get_text(" "))
            c["strings"] = [clean(x) for x in c["node"].stripped_strings]
        else:
            c["strings"] = []
    return found


def parse_rules(text):
    """Allow/Disallow lines of the group for this program's name, or of the * group."""
    groups, cur, in_agents = [], None, False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not in_agents:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(v.lower())
            in_agents = True
            continue
        in_agents = False
        if cur is None or k not in ("allow", "disallow"):
            continue
        if not v:
            continue  # an empty Disallow allows everything
        if not v.startswith("/") and not v.startswith("*"):
            v = "/" + v
        cur["rules"].append((k == "allow", v))
    token = UA.split("/", 1)[0].lower()  # this program's name, "world-dog-roster"
    mine = [g for g in groups if token in g["agents"]]
    pick = mine or [g for g in groups if "*" in g["agents"]]
    return [r for g in pick for r in g["rules"]]


def _match(pattern, path):
    rx = re.escape(pattern).replace(r"\*", ".*")
    if rx.endswith(r"\$"):
        rx = rx[:-2] + "$"
    return re.match(rx, path) is not None

