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
# Breed names: a hand-made table, because machine translation turns breed names into nonsense.
# Each row: names in LANGS order, then other spellings seen on the sources. Unknown breeds stay in the original.
BREEDS = [
    ["混種", "Mixed breed", "ミックス", "Mischling", "Croisé", "Mieszaniec", "Mestizo", "Meticcio",
     "混種犬", "Mixed", "Mix", "Mixed Breed", "雑種", "Mongrel", "Crossbreed", "Cross breed", "Unknown mix"],
    ["德國牧羊犬", "German Shepherd", "ジャーマン・シェパード", "Deutscher Schäferhund", "Berger allemand",
     "Owczarek niemiecki", "Pastor alemán", "Pastore tedesco", "German Shepherd Dog", "ジャーマンシェパード", "德國狼犬", "狼犬"],
    ["拉布拉多犬", "Labrador Retriever", "ラブラドール・レトリーバー", "Labrador Retriever", "Labrador retriever",
     "Labrador retriever", "Labrador retriever", "Labrador retriever", "Labrador", "Lab", "ラブラドール",
     "ラブラドールレトリバー", "ラブラドールレトリーバー", "拉不拉多", "拉布拉多"],
    ["黃金獵犬", "Golden Retriever", "ゴールデン・レトリーバー", "Golden Retriever", "Golden retriever",
     "Golden retriever", "Golden retriever", "Golden retriever", "ゴールデンレトリバー", "ゴールデンレトリーバー", "Golden"],
    ["吉娃娃", "Chihuahua", "チワワ", "Chihuahua", "Chihuahua", "Chihuahua", "Chihuahua", "Chihuahua", "吉娃娃犬"],
    ["柴犬", "Shiba Inu", "柴犬", "Shiba Inu", "Shiba Inu", "Shiba Inu", "Shiba Inu", "Shiba Inu", "Shiba"],
    ["玩具貴賓犬", "Toy Poodle", "トイ・プードル", "Toypudel", "Caniche toy", "Pudel toy", "Caniche toy", "Barboncino toy",
     "トイプードル"],
    ["貴賓犬", "Poodle", "プードル", "Pudel", "Caniche", "Pudel", "Caniche", "Barboncino", "貴賓", "Standard Poodle"],
    ["比利時瑪連萊犬", "Belgian Malinois", "ベルジアン・マリノア", "Malinois", "Malinois", "Owczarek belgijski Malinois",
     "Malinois", "Malinois", "Malinois", "Belgian Shepherd Malinois", "Belgian Shepherd"],
    ["波登可犬", "Podenco", "ポデンコ", "Podenco", "Podenco", "Podenco", "Podenco", "Podenco"],
    ["美國斯塔福郡㹴", "American Staffordshire Terrier", "アメリカン・スタッフォードシャー・テリア",
     "American Staffordshire Terrier", "American Staffordshire Terrier", "American Staffordshire Terrier",
     "American Staffordshire Terrier", "American Staffordshire Terrier", "AmStaff", "Amstaff"],
    ["斯塔福郡鬥牛㹴", "Staffordshire Bull Terrier", "スタッフォードシャー・ブル・テリア", "Staffordshire Bullterrier",
     "Staffordshire Bull Terrier", "Staffordshire Bull Terrier", "Staffordshire Bull Terrier", "Staffordshire Bull Terrier",
     "Staffy", "Staffie"],
    ["靈緹犬", "Greyhound", "グレーハウンド", "Greyhound", "Lévrier anglais", "Chart angielski", "Galgo inglés",
     "Levriero inglese"],
    ["西班牙靈緹犬", "Galgo Español", "ガルゴ・エスパニョール", "Galgo Español", "Lévrier espagnol", "Galgo hiszpański",
     "Galgo español", "Levriero spagnolo", "Galgo"],
    ["比特犬", "Pit Bull", "ピット・ブル", "Pitbull", "Pitbull", "Pitbull", "Pitbull", "Pitbull", "Pit Bull Terrier",
     "American Pit Bull Terrier", "Pitbull", "ピットブル"],
    ["邊境牧羊犬", "Border Collie", "ボーダー・コリー", "Border Collie", "Border Collie", "Border Collie", "Border Collie",
     "Border Collie", "ボーダーコリー"],
    ["哈士奇", "Siberian Husky", "シベリアン・ハスキー", "Siberian Husky", "Husky de Sibérie", "Husky syberyjski",
     "Husky siberiano", "Siberian Husky", "Husky", "ハスキー", "シベリアンハスキー"],
    ["英國鬥牛犬", "English Bulldog", "ブルドッグ", "Englische Bulldogge", "Bouledogue anglais", "Buldog angielski",
     "Bulldog inglés", "Bulldog inglese", "Bulldog"],
    ["法國鬥牛犬", "French Bulldog", "フレンチ・ブルドッグ", "Französische Bulldogge", "Bouledogue français",
     "Buldog francuski", "Bulldog francés", "Bulldog francese", "フレンチブルドッグ", "法鬥"],
    ["博美犬", "Pomeranian", "ポメラニアン", "Zwergspitz", "Spitz nain", "Szpic miniaturowy", "Pomerania",
     "Volpino di Pomerania", "博美"],
    ["臘腸犬", "Dachshund", "ダックスフンド", "Dackel", "Teckel", "Jamnik", "Teckel", "Bassotto", "Miniature Dachshund",
     "ミニチュアダックスフンド", "ミニチュア・ダックスフンド", "ダックスフント", "ミニチュアダックス", "臘腸"],
    ["傑克羅素㹴", "Jack Russell Terrier", "ジャック・ラッセル・テリア", "Jack Russell Terrier", "Jack Russell Terrier",
     "Jack Russell Terrier", "Jack Russell Terrier", "Jack Russell Terrier", "ジャックラッセルテリア", "Jack Russell"],
    ["米格魯", "Beagle", "ビーグル", "Beagle", "Beagle", "Beagle", "Beagle", "Beagle", "比格犬"],
    ["西施犬", "Shih Tzu", "シー・ズー", "Shih Tzu", "Shih Tzu", "Shih Tzu", "Shih Tzu", "Shih Tzu", "シーズー", "西施"],
    ["瑪爾濟斯", "Maltese", "マルチーズ", "Malteser", "Bichon maltais", "Maltańczyk", "Maltés", "Maltese", "瑪爾濟斯犬"],
    ["約克夏㹴", "Yorkshire Terrier", "ヨークシャー・テリア", "Yorkshire Terrier", "Yorkshire Terrier", "Yorkshire Terrier",
     "Yorkshire Terrier", "Yorkshire Terrier", "ヨークシャーテリア", "約克夏", "Yorkie"],
    ["柯基犬", "Welsh Corgi", "ウェルシュ・コーギー", "Welsh Corgi", "Welsh Corgi", "Welsh Corgi", "Welsh Corgi",
     "Welsh Corgi", "Corgi", "Pembroke Welsh Corgi", "コーギー", "柯基"],
    ["拳師犬", "Boxer", "ボクサー", "Boxer", "Boxer", "Bokser", "Bóxer", "Boxer"],
    ["羅威納犬", "Rottweiler", "ロットワイラー", "Rottweiler", "Rottweiler", "Rottweiler", "Rottweiler", "Rottweiler"],
    ["杜賓犬", "Dobermann", "ドーベルマン", "Dobermann", "Dobermann", "Doberman", "Dóberman", "Dobermann",
     "Doberman", "Doberman Pinscher"],
    ["卡斯羅犬", "Cane Corso", "カネ・コルソ", "Cane Corso", "Cane Corso", "Cane Corso", "Cane Corso", "Cane Corso"],
    ["澳洲牧羊犬", "Australian Shepherd", "オーストラリアン・シェパード", "Australian Shepherd", "Berger australien",
     "Owczarek australijski", "Pastor australiano", "Pastore australiano", "Aussie"],
    ["可卡犬", "Cocker Spaniel", "コッカー・スパニエル", "Cocker Spaniel", "Cocker", "Cocker spaniel", "Cocker spaniel",
     "Cocker spaniel", "American Cocker Spaniel", "English Cocker Spaniel", "コッカースパニエル", "Spaniel"],
    ["牧羊犬", "Shepherd", "シェパード", "Schäferhund", "Berger", "Owczarek", "Pastor", "Pastore"],
    ["㹴犬", "Terrier", "テリア", "Terrier", "Terrier", "Terier", "Terrier", "Terrier"],
    ["獵犬", "Hound", "ハウンド", "Laufhund", "Chien courant", "Pies gończy", "Sabueso", "Segugio"],
    ["指示犬", "Pointer", "ポインター", "Vorstehhund", "Chien d'arrêt", "Wyżeł", "Perro de muestra", "Cane da ferma"],
    ["台灣犬", "Taiwan Dog", "台湾犬", "Taiwanhund", "Chien de Taïwan", "Pies tajwański", "Perro de Taiwán",
     "Cane di Taiwan", "Formosan Mountain Dog", "土狗"],
    ["騎士查理王小獵犬", "Cavalier King Charles Spaniel", "キャバリア・キング・チャールズ・スパニエル",
     "Cavalier King Charles Spaniel", "Cavalier King Charles", "Cavalier King Charles spaniel",
     "Cavalier King Charles", "Cavalier King Charles", "キャバリア", "Cavalier"],
    ["蝴蝶犬", "Papillon", "パピヨン", "Papillon", "Papillon", "Papillon", "Papillón", "Papillon"],
    ["巴哥犬", "Pug", "パグ", "Mops", "Carlin", "Mops", "Carlino", "Carlino"],
    ["雪納瑞", "Schnauzer", "シュナウザー", "Schnauzer", "Schnauzer", "Sznaucer", "Schnauzer", "Schnauzer",
     "Miniature Schnauzer", "ミニチュアシュナウザー", "ミニチュア・シュナウザー"],
    ["迷你品", "Miniature Pinscher", "ミニチュア・ピンシャー", "Zwergpinscher", "Pinscher nain", "Pinczer miniaturowy",
     "Pinscher miniatura", "Pinscher nano", "ミニチュアピンシャー", "Pinscher"],
    ["秋田犬", "Akita", "秋田犬", "Akita", "Akita", "Akita", "Akita", "Akita"],
    ["比熊犬", "Bichon Frisé", "ビション・フリーゼ", "Bichon Frisé", "Bichon frisé", "Bichon frise", "Bichón frisé",
     "Bichon frisé", "Bichon", "ビションフリーゼ", "Bichon Frise"],
    ["大丹犬", "Great Dane", "グレート・デーン", "Deutsche Dogge", "Dogue allemand", "Dog niemiecki", "Gran danés", "Alano",
     "グレートデーン"],
    ["澳洲牧牛犬", "Australian Cattle Dog", "オーストラリアン・キャトル・ドッグ", "Australian Cattle Dog",
     "Bouvier australien", "Australijski pies pasterski", "Boyero australiano", "Australian Cattle Dog", "Blue Heeler", "Heeler"],
    ["牧羊犬（柯利）", "Collie", "コリー", "Collie", "Colley", "Owczarek szkocki", "Collie", "Collie", "Rough Collie"],
    ["坎高犬", "Kangal", "カンガール", "Kangal", "Kangal", "Kangal", "Kangal", "Kangal", "Anatolian Shepherd", "Anatolian Shepherd Dog"],
    ["美國惡霸犬", "American Bully", "アメリカン・ブリー", "American Bully", "American Bully", "American Bully",
     "American Bully", "American Bully"],
    ["牛頭㹴", "Bull Terrier", "ブル・テリア", "Bullterrier", "Bull terrier", "Bulterier", "Bull terrier", "Bull terrier"],
    ["美國鬥牛犬", "American Bulldog", "アメリカン・ブルドッグ", "Amerikanische Bulldogge", "Bouledogue américain",
     "Buldog amerykański", "Bulldog americano", "Bulldog americano"],
    ["獒犬", "Mastiff", "マスティフ", "Mastiff", "Mastiff", "Mastif", "Mastín", "Mastino", "Spanish Mastiff", "Mastín Español"],
    ["大白熊犬", "Great Pyrenees", "グレート・ピレニーズ", "Pyrenäenberghund", "Montagne des Pyrénées", "Pirenejski pies górski",
     "Montaña de los Pirineos", "Cane da montagna dei Pirenei", "Pyrenean Mountain Dog"],
    ["沙皮狗", "Shar Pei", "シャー・ペイ", "Shar-Pei", "Shar-Peï", "Shar pei", "Shar Pei", "Shar Pei", "Shar-Pei"],
    ["布列塔尼獵犬", "Brittany", "ブリタニー・スパニエル", "Epagneul Breton", "Épagneul breton", "Epagneul bretoński",
     "Epagneul bretón", "Epagneul breton", "Brittany Spaniel", "Epagneul Breton"],
    ["維茲拉犬", "Vizsla", "ハンガリアン・ビズラ", "Magyar Vizsla", "Braque hongrois", "Wyżeł węgierski", "Braco húngaro",
     "Vizsla", "Hungarian Vizsla"],
    ["德國短毛指示犬", "German Shorthaired Pointer", "ジャーマン・ショートヘアード・ポインター", "Deutsch Kurzhaar",
     "Braque allemand", "Wyżeł niemiecki krótkowłosy", "Braco alemán", "Bracco tedesco", "Deutsch Kurzhaar"],
    ["勒車犬", "Lurcher", "ラーチャー", "Lurcher", "Lurcher", "Lurcher", "Lurcher", "Lurcher"],
    ["伯恩山犬", "Bernese Mountain Dog", "バーニーズ・マウンテン・ドッグ", "Berner Sennenhund", "Bouvier bernois",
     "Berneński pies pasterski", "Boyero de Berna", "Bovaro del Bernese", "バーニーズ", "バーニーズマウンテンドッグ"],
]
MIX = re.compile(r"^(.+?)[\s\-・]*(?:\(mix\)|mix(?:ed)?|ミックス|混種|混)$", re.I)
MIX_FMT = ["{}混種", "{} mix", "{}ミックス", "{}-Mix", "{} croisé", "{} (mieszaniec)", "{} (mestizo)", "{} (meticcio)"]


def _key(s):
    return re.sub(r"[\s.\-・'’()（）]+", "", s).lower()


BREED_KEY = {}
for row in BREEDS:
    for name in row:
        BREED_KEY.setdefault(_key(name), row[:8])


def breed_names(text):
    """The breed in every page language, or None if the breed is not in the table."""
    row = BREED_KEY.get(_key(text))
    if row:
        return row
    m = MIX.match(text.strip())
    if m:
        base = BREED_KEY.get(_key(m.group(1)))
        if base and base[1] != "Mixed breed":
            return [MIX_FMT[i].format(base[i]) for i in range(8)]
    return None


AGE = re.compile(r"^(?:約)?(?:(\d+)歲)?(?:(\d+)個月)?$")
BAD = re.compile(r"(.{1,6}?)\1{3,}")  # the same piece repeated: a broken translation


def detect(s):
    if re.search(r"[぀-ヿ]", s):
        return "ja"
    if re.search(r"[㐀-鿿]", s):
        return "zh-TW"
    return "en"


def collect():
    texts, breeds = set(), set()
    files = glob.glob(os.path.join(DATA, "c", "*.json"))
    files += [os.path.join(DATA, x) for x in ("help.json", "nophoto.json", "orgs.json")]
    for fn in files:
        try:
            rows = json.load(open(fn, encoding="utf-8"))
        except Exception:
            continue
        for r in rows:
            if isinstance(r.get("breed"), str) and r["breed"].strip():
                breeds.add(r["breed"].strip())
            for field in ("note", "age"):
                v = r.get(field)
                if not isinstance(v, str) or not v.strip():
                    continue
                if field == "age" and AGE.match(v.strip()):
                    continue  # ages like 2歲3個月 are written out by the page itself
                for part in v.split("｜"):
                    part = part.strip()
                    if part and not re.fullmatch(r"[\d\s.,:/()\-–+%$€£¥]+", part):
                        texts.add(part[:300])
    return texts, breeds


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
            res = translator.translate_batch(toks, beam_size=4, length_penalty=0.2, repetition_penalty=1.2,
                                             no_repeat_ngram_size=4, max_batch_size=64, max_decoding_length=160,
                                             replace_unknowns=True, **kw)
            for r in res:
                hyp = r.hypotheses[0]
                if prefix and hyp and hyp[0] == prefix:
                    hyp = hyp[1:]
                text = sp.decode_pieces(hyp).replace("\u2581", " ").strip()
                out.append(text)
        return [x if ok(src, x) else "" for src, x in zip(texts, out)]


def ok(src, out):
    """Reject output that is empty, far longer than the source, or repeats itself."""
    return bool(out) and len(out) <= 3 * len(src) + 20 and not BAD.search(out)


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    cache_path = os.path.join(OUT, "cache2.json")  # notes only; breed names come from the table
    try:
        cache = json.load(open(cache_path, encoding="utf-8"))
    except Exception:
        cache = {}
    texts, breeds = collect()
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
    def tidy(x):
        return re.sub(r"\s+", " ", (x or "").replace("\u2581", " ")).strip()

    breed_rows = {b: breed_names(b) for b in breeds}
    print(f"{len(breeds)} breed names, {sum(1 for v in breed_rows.values() if v)} found in the table", flush=True)
    old = os.path.join(OUT, "cache.json")
    if os.path.exists(old):
        os.remove(old)
    for li, lang in enumerate(LANGS):
        m = {k: v[li] for k, v in FIXED.items()}
        for b, row in breed_rows.items():
            if row and row[li] != b:
                m[b] = row[li]
        for t, v in cache.items():
            # a language whose model is not available yet shows the English translation instead of the original
            x = tidy(v.get(lang) or ("" if lang == detect(t) else v.get("en")))
            if x and x != t:
                m[t] = x
        with open(os.path.join(OUT, f"{lang}.json"), "w", encoding="utf-8") as fh:
            json.dump(m, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
