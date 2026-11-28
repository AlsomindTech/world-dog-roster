"""Translate the free-text fields (breed, notes) into the page languages with free open-source models.

Runs after run.py on the GitHub runner. No AI service is called: the models are Argos Translate packages
(OpenNMT models run with CTranslate2 on the runner's CPU). Names (dog, shelter, city) are not translated.

Results are kept in site/data/i18n/cache.json so each text is translated once; only new text is translated
each day. Output: site/data/i18n/<lang>.json, one map {original text: translation} per page language.
"""
import glob
import json
import os
import re
import sys
import time
import zipfile

import requests

SITE = os.path.abspath(os.environ.get("SITE_DIR") or "site")
DATA = os.path.join(SITE, "data")
OUT = os.path.join(DATA, "i18n")
MODELS = os.path.expanduser(os.environ.get("MODEL_DIR") or "~/.cache/argos-models")
TIME_LIMIT = int(os.environ.get("TRANSLATE_SECONDS") or 1800)
INDEX = "https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json"
# the model host refuses requests that do not say who they are, so send the project's name like the scraper does
UA = {"User-Agent": "world-dog-roster/1.0 (+https://github.com/AlsomindTech/world-dog-roster; translation models)"}

LANGS = ["zh-TW", "en", "ja", "de", "fr", "pl", "es", "it"]  # page languages
CODE = {"zh-TW": "zt", "en": "en", "ja": "ja", "de": "de", "fr": "fr", "pl": "pl", "es": "es", "it": "it"}

# Short fixed values and the program's own phrases: written by hand, not machine translated.
FIXED = {
    "公": ["公", "Male", "オス", "Rüde", "Mâle", "Samiec", "Macho", "Maschio"],
    "母": ["母", "Female", "メス", "Hündin", "Femelle", "Samica", "Hembra", "Femmina"],
    "公（已結紮）": ["公（已結紮）", "Male (neutered)", "オス（去勢済み）", "Rüde (kastriert)", "Mâle (castré)",
                "Samiec (wykastrowany)", "Macho (castrado)", "Maschio (castrato)"],
    "母（已結紮）": ["母（已結紮）", "Female (spayed)", "メス（避妊済み）", "Hündin (kastriert)", "Femelle (stérilisée)",
                "Samica (wysterylizowana)", "Hembra (esterilizada)", "Femmina (sterilizzata)"],
    "未標示": [""] * 8,
    "成犬": ["成犬", "Adult", "成犬", "Erwachsen", "Adulte", "Dorosły", "Adulto", "Adulto"],
    "幼犬": ["幼犬", "Puppy", "子犬", "Welpe", "Chiot", "Szczeniak", "Cachorro", "Cucciolo"],
    "小型": ["小型", "Small", "小型", "Klein", "Petit", "Mały", "Pequeño", "Piccolo"],
    "中型": ["中型", "Medium", "中型", "Mittel", "Moyen", "Średni", "Mediano", "Medio"],
    "大型": ["大型", "Large", "大型", "Groß", "Grand", "Duży", "Grande", "Grande"],
    "已結紮": ["已結紮", "Neutered", "不妊・去勢済み", "Kastriert", "Stérilisé", "Sterylizowany", "Esterilizado",
            "Sterilizzato"],
    "混種": ["混種", "Mixed breed", "ミックス", "Mischling", "Croisé", "Mieszaniec", "Mestizo", "Meticcio"],
    "混種犬": ["混種犬", "Mixed breed", "ミックス", "Mischling", "Croisé", "Mieszaniec", "Mestizo", "Meticcio"],
    "小型（11 公斤以下）": ["小型（11 公斤以下）", "Small (under 11 kg)", "小型（11kg未満）", "Klein (unter 11 kg)",
                    "Petit (moins de 11 kg)", "Mały (poniżej 11 kg)", "Pequeño (menos de 11 kg)",
                    "Piccolo (meno di 11 kg)"],
    "中型（11–24 公斤）": ["中型（11–24 公斤）", "Medium (11–24 kg)", "中型（11〜24kg）", "Mittel (11–24 kg)",
                     "Moyen (11–24 kg)", "Średni (11–24 kg)", "Mediano (11–24 kg)", "Medio (11–24 kg)"],
    "大型（25–30 公斤）": ["大型（25–30 公斤）", "Large (25–30 kg)", "大型（25〜30kg）", "Groß (25–30 kg)",
                     "Grand (25–30 kg)", "Duży (25–30 kg)", "Grande (25–30 kg)", "Grande (25–30 kg)"],
    "特大型（30 公斤以上）": ["特大型（30 公斤以上）", "Extra large (over 30 kg)", "超大型（30kg以上）",
                     "Sehr groß (über 30 kg)", "Très grand (plus de 30 kg)", "Bardzo duży (ponad 30 kg)",
                     "Muy grande (más de 30 kg)", "Molto grande (oltre 30 kg)"],
    "緊急：可能很快被安樂死": ["緊急：可能很快被安樂死", "Urgent: may be put to sleep soon", "緊急：まもなく安楽死の可能性",
                    "Dringend: droht bald eingeschläfert zu werden", "Urgent : risque d'euthanasie prochaine",
                    "Pilne: może wkrótce zostać uśpiony", "Urgente: podría ser sacrificado pronto",
                    "Urgente: potrebbe essere soppresso a breve"],
    "園區長住狗，徵求每月助養（您認我養）": ["園區長住狗，徵求每月助養（您認我養）",
                           "Lives at the shelter long-term; looking for monthly sponsors",
                           "園で長期生活中、毎月の支援者を募集", "Lebt dauerhaft im Tierheim; sucht monatliche Paten",
                           "Vit au refuge à long terme ; cherche des parrains mensuels",
                           "Mieszka w schronisku na stałe; szuka stałych darczyńców",
                           "Vive en el refugio a largo plazo; busca padrinos mensuales",
                           "Vive al rifugio a lungo termine; cerca sostenitori mensili"],
    "徵求認養家庭或中途": ["徵求認養家庭或中途", "Looking for an adoptive or foster home", "里親または一時預かりを募集",
                  "Sucht ein Zuhause oder eine Pflegestelle", "Cherche une famille adoptive ou d'accueil",
                  "Szuka domu stałego lub tymczasowego", "Busca hogar de adopción o de acogida",
                  "Cerca famiglia adottiva o stallo"],
    "醫療個案，接受捐款": ["醫療個案，接受捐款", "Medical case, accepting donations", "治療中、寄付を受付中",
                  "Medizinischer Fall, Spenden willkommen", "Cas médical, dons acceptés",
                  "Przypadek medyczny, przyjmujemy darowizny", "Caso médico, se aceptan donaciones",
                  "Caso medico, si accettano donazioni"],
    "救援或醫療中，徵求助養": ["救援或醫療中，徵求助養", "In rescue or treatment; looking for sponsors", "保護・治療中、支援者を募集",
                    "In Rettung oder Behandlung; sucht Paten", "En sauvetage ou en soins ; cherche des parrains",
                    "W trakcie ratowania lub leczenia; szuka darczyńców", "En rescate o tratamiento; busca padrinos",
                    "In salvataggio o in cura; cerca sostenitori"],
}
AGE = re.compile(r"^(?:約)?(?:(\d+)歲)?(?:(\d+)個月)?$")


def detect(s):
    if re.search(r"[぀-ヿ]", s):
        return "ja"
    if re.search(r"[㐀-鿿]", s):
        return "zh-TW"
    return "en"


def collect():
    texts = set()
    files = glob.glob(os.path.join(DATA, "c", "*.json"))
    files += [os.path.join(DATA, x) for x in ("help.json", "nophoto.json", "orgs.json")]
    for fn in files:
        try:
            rows = json.load(open(fn, encoding="utf-8"))
        except Exception:
            continue
        for r in rows:
            for field in ("breed", "note", "age"):
                v = r.get(field)
                if not isinstance(v, str) or not v.strip():
                    continue
                if field == "age" and AGE.match(v.strip()):
                    continue  # ages like 2歲3個月 are written out by the page itself
                for part in v.split("｜"):
                    part = part.strip()
                    if part and not re.fullmatch(r"[\d\s.,:/()\-–+%$€£¥]+", part):
                        texts.add(part[:300])
    return texts


class Engine:
    def __init__(self):
        self.index = None
        self.loaded = {}

    def _index(self):
        if self.index is None:
            r = requests.get(INDEX, headers=UA, timeout=60)
            r.raise_for_status()
            self.index = r.json()
        return self.index

    def load(self, src, dst):
        key = f"{src}_{dst}"
        if key in self.loaded:
            return self.loaded[key]
        import ctranslate2
        import sentencepiece
        home = os.path.join(MODELS, key)
        if not os.path.isdir(home):
            pkg = next(p for p in self._index() if p.get("from_code") == src and p.get("to_code") == dst)
            os.makedirs(MODELS, exist_ok=True)
            zpath = home + ".zip"
            url = next(u for u in pkg["links"] if u.startswith("http"))
            print(f"downloading model {key} from {url}", flush=True)
            with requests.get(url, headers=UA, timeout=300, stream=True) as r:
                if r.status_code != 200:
                    raise RuntimeError(f"model download {url} answered {r.status_code}")
                with open(zpath, "wb") as fh:
                    for block in r.iter_content(1 << 20):
                        fh.write(block)
            with zipfile.ZipFile(zpath) as z:
                z.extractall(home)
            os.remove(zpath)
        model_dir = sp_path = meta = None
        other_sp = []
        for root, dirs, files in os.walk(home):
            if "model.bin" in files and model_dir is None:
                model_dir = root
            if "sentencepiece.model" in files and sp_path is None:
                sp_path = os.path.join(root, "sentencepiece.model")
            other_sp += [os.path.join(root, f) for f in files if f.endswith(".model") and "stanza" not in root]
            if "metadata.json" in files and meta is None:
                meta = json.load(open(os.path.join(root, "metadata.json"), encoding="utf-8"))
        sp_path = sp_path or (other_sp[0] if other_sp else None)
        if not model_dir or not sp_path:
            listing = [os.path.relpath(os.path.join(r, f), home) for r, _, fs in os.walk(home) for f in fs][:30]
            raise RuntimeError(f"model {key}: files not recognised: {listing}")
        translator = ctranslate2.Translator(model_dir, device="cpu", inter_threads=1, intra_threads=os.cpu_count() or 2)
        sp = sentencepiece.SentencePieceProcessor(model_file=sp_path)
        prefix = (meta or {}).get("target_prefix") or ""
        self.loaded[key] = (translator, sp, prefix)
        return self.loaded[key]

    def translate(self, src, dst, texts):
        if not texts:
            return []
        translator, sp, prefix = self.load(src, dst)
        out = []
        for i in range(0, len(texts), 64):
            chunk = texts[i:i + 64]
            toks = [sp.encode(t, out_type=str) for t in chunk]
            kw = {"target_prefix": [[prefix]] * len(toks)} if prefix else {}
            res = translator.translate_batch(toks, beam_size=2, max_batch_size=64, max_decoding_length=200,
                                             replace_unknowns=True, **kw)
            for r in res:
                hyp = r.hypotheses[0]
                if prefix and hyp and hyp[0] == prefix:
                    hyp = hyp[1:]
                out.append(sp.decode(hyp).strip())
        return out


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    cache_path = os.path.join(OUT, "cache.json")
    try:
        cache = json.load(open(cache_path, encoding="utf-8"))
    except Exception:
        cache = {}
    texts = collect()
    todo = sorted(t for t in texts if t not in FIXED and any(l not in cache.get(t, {}) for l in LANGS))
    todo.sort(key=lambda t: t in cache)  # text never translated first
    print(f"{len(texts)} texts, {len(todo)} need translation", flush=True)
    eng = Engine()
    done = 0
    broken = {}
    by_src = {}
    for t in todo:
        by_src.setdefault(detect(t), []).append(t)
    try:
        for src, items in by_src.items():
            for i in range(0, len(items), 256):
                if time.time() - t0 > TIME_LIMIT:
                    raise TimeoutError
                batch = items[i:i + 256]
                english = batch if src == "en" else eng.translate(CODE[src], "en", batch)
                for t, e in zip(batch, english):
                    cache.setdefault(t, {})[src] = t
                    cache[t]["en"] = e
                for lang in LANGS:
                    if lang in (src, "en") or lang in broken:
                        continue
                    if time.time() - t0 > TIME_LIMIT:
                        raise TimeoutError
                    try:
                        res = eng.translate("en", CODE[lang], english)
                    except Exception as e:  # one bad model must not stop the other languages
                        broken[lang] = f"{type(e).__name__}: {str(e)[:300]}"
                        print(f"  {lang} skipped: {broken[lang]}", flush=True)
                        continue
                    for t, x in zip(batch, res):
                        cache[t][lang] = x
                done += len(batch)
                print(f"  {src}: {done}/{len(todo)} translated ({time.time() - t0:.0f}s)", flush=True)
    except TimeoutError:
        print("time limit reached; the rest is translated in the next run", flush=True)
    except Exception as e:
        print(f"translation stopped: {type(e).__name__}: {e}", flush=True)
    # keep only text still in use, so the cache does not grow forever
    cache = {t: v for t, v in cache.items() if t in texts}
    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump(cache, fh, ensure_ascii=False, separators=(",", ":"))
    for li, lang in enumerate(LANGS):
        m = {k: v[li] for k, v in FIXED.items()}
        for t, v in cache.items():
            if v.get(lang) and v[lang] != t:
                m[t] = v[lang]
        with open(os.path.join(OUT, f"{lang}.json"), "w", encoding="utf-8") as fh:
            json.dump(m, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
