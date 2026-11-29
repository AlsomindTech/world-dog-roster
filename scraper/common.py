"""Shared HTTP helpers: one polite session, robots.txt checks, per-host delay, retries."""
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
        self.robots = {}
        self.robots_status = {}
        self.host_delay = {}  # host -> minimum seconds between requests, for sites that ask for more
        self.count = 0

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
                elif status >= 400:
                    rp.parse([])
                else:
                    rp.parse(r.text.splitlines())
            except Exception:
                rp.parse([])
            self.robots[base] = rp
        return self.robots[base]

    def allowed(self, url):
        return self._robots(url).can_fetch(UA, url)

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
                return r
            except requests.RequestException as e:
                err = e
                time.sleep(5 * (i + 1))
        raise err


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


def cards(html_text, base, href_re, max_up=5):
    """Find listing cards: links whose address matches href_re, each with its nearest picture.

    Returns {link: {"link", "img", "text", "title", "node"}} in page order.
    """
    import re
    from urllib.parse import urljoin
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_text, "lxml")
    rx = re.compile(href_re)
    found = {}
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
            if len({l for l in links if rx.search(l)}) > 1:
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
