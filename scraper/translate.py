"""Translate the free-text fields into the page languages with free open-source models.

Runs after run.py on the GitHub runner. No AI service is called: the models are quickmt translation models
(open, CC BY 4.0, run with CTranslate2 on the runner's CPU). Names (dog, shelter, city) are not translated.
Breed names come from a hand-made table (BREEDS), because models translate breed names badly.

Results are kept in site/data/i18n/cache4.json so each text is translated once; only new text is translated
each day. Output: site/data/i18n/<lang>.json, one map {original text: translation} per page language.
"""
import glob
import json
import os
import re
import sys
import shutil
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scraper import more_breeds  # noqa: E402
from scraper.kinds import KINDS  # noqa: E402
from scraper.species import CAT, OTHER, site_dir  # noqa: E402

SITE = os.path.abspath(os.environ.get("SITE_DIR") or "site")
DATA = os.path.join(site_dir(SITE), "data")
OUT = os.path.join(DATA, "i18n")
MODELS = os.path.expanduser(os.environ.get("MODEL_DIR") or "~/.cache/quickmt-models")
TIME_LIMIT = int(os.environ.get("TRANSLATE_SECONDS") or 1800)
# say who is downloading, like the scraper does
UA = {"User-Agent": "world-dog-roster/1.0 (+https://github.com/AlsomindTech/world-dog-roster; translation models)"}

LANGS = ["zh-TW", "en", "ja", "de", "fr", "pl", "es", "it"]  # page languages
CODE = {"zh-TW": "zh", "en": "en", "ja": "ja", "de": "de", "fr": "fr", "pl": "pl", "es": "es", "it": "it",
        "ko": "ko", "nl": "nl", "pt": "pt", "cs": "cs", "sv": "sv", "da": "da", "hu": "hu"}  # from "ko" on: source languages only

# Short fixed values and the program's own phrases: written by hand, not machine translated.
FIXED = {
    # short labels on the sources page (from README.md)
    "聯絡：": ["聯絡：", "Contact:", "お問い合わせ：", "Kontakt:", "Contact :", "Kontakt:", "Contacto:", "Contatto:"],
    "贊助：": ["贊助：", "Support:", "応援：", "Unterstützen:", "Soutenir :", "Wsparcie:", "Apoyo:", "Sostegno:"],
    "網頁：": ["網頁：", "Website:", "ウェブサイト：", "Website:", "Site web :", "Strona:", "Sitio web:", "Sito web:"],
    "讀取規則：": ["讀取規則：", "How the websites are read:", "読み込みのルール：", "So werden die Websites gelesen:",
               "Règles de lecture des sites :", "Zasady odczytu stron:", "Cómo se leen los sitios:", "Come vengono letti i siti:"],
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
    "特大型": ["特大型", "Extra large", "超大型", "Sehr groß", "Très grand", "Bardzo duży", "Muy grande", "Molto grande"],
    "青年犬": ["青年犬", "Young", "若犬", "Junghund", "Jeune", "Młody", "Joven", "Giovane"],
    "老犬": ["老犬", "Senior", "シニア犬", "Senior", "Senior", "Senior", "Mayor", "Anziano"],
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
    # what the forms of single shelters say besides the facts (forms.py)
    "目前在寄養家庭": ["目前在寄養家庭", "Living in a foster home", "預かり家庭で生活中", "Lebt auf einer Pflegestelle", "En famille d'accueil",
                "Mieszka w domu tymczasowym", "En casa de acogida", "In affido temporaneo"],
    "已等待很久": ["已等待很久", "Has been waiting for a long time", "長い間、家族を待っています", "Wartet schon lange", "Attend depuis longtemps",
              "Od dawna czeka na dom", "Lleva mucho tiempo esperando", "Aspetta da molto tempo"],
    "需要有經驗的飼主": ["需要有經驗的飼主", "Needs an experienced owner", "飼育経験のある方を希望", "Braucht erfahrene Halter", "Adoptant expérimenté souhaité",
                 "Wymaga doświadczonego opiekuna", "Necesita un adoptante con experiencia", "Richiede un proprietario esperto"],
    "只能成對領養": ["只能成對領養", "Only adopted together with a partner", "2匹一緒の譲渡のみ", "Vermittlung nur zu zweit", "Adoption par deux uniquement",
               "Adopcja tylko w parze", "Solo se adopta en pareja", "Adozione solo in coppia"],
    "緊急": ["緊急", "Urgent", "緊急", "Dringend", "Urgent", "Pilne", "Urgente", "Urgente"],
    "可與小孩同住": ["可與小孩同住", "Good with children", "子どもと暮らせます", "Verträglich mit Kindern", "S’entend avec les enfants",
               "Dobry dla dzieci", "Compatible con niños", "Va d’accordo con i bambini"],
    "可與狗同住": ["可與狗同住", "Good with dogs", "犬と暮らせます", "Verträglich mit Hunden", "S’entend avec les chiens",
              "Dogaduje się z psami", "Compatible con perros", "Va d’accordo con i cani"],
    "可與貓同住": ["可與貓同住", "Good with cats", "猫と暮らせます", "Verträglich mit Katzen", "S’entend avec les chats",
              "Dogaduje się z kotami", "Compatible con gatos", "Va d’accordo con i gatti"],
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
if CAT:  # the words that are different for a cat
    FIXED.update({
        "公": ["公", "Male", "オス", "Kater", "Mâle", "Kocur", "Macho", "Maschio"],
        "母": ["母", "Female", "メス", "Katze (weiblich)", "Femelle", "Kotka", "Hembra", "Femmina"],
        "公（已結紮）": ["公（已結紮）", "Male (neutered)", "オス（去勢済み）", "Kater (kastriert)", "Mâle (castré)",
                    "Kocur (wykastrowany)", "Macho (castrado)", "Maschio (castrato)"],
        "母（已結紮）": ["母（已結紮）", "Female (spayed)", "メス（避妊済み）", "Katze (weiblich, kastriert)",
                    "Femelle (stérilisée)", "Kotka (wysterylizowana)", "Hembra (esterilizada)", "Femmina (sterilizzata)"],
        "成貓": ["成貓", "Adult", "成猫", "Erwachsen", "Adulte", "Dorosły", "Adulto", "Adulto"],
        "幼貓": ["幼貓", "Kitten", "子猫", "Kätzchen", "Chaton", "Kociak", "Gatito", "Gattino"],
        "年輕": ["年輕", "Young", "若い", "Jung", "Jeune", "Młody", "Joven", "Giovane"],
        "老貓": ["老貓", "Senior", "シニア猫", "Senior", "Senior", "Senior", "Mayor", "Anziano"],
    })
    for k in ("成犬", "幼犬", "老犬", "青年犬", "混種犬", "園區長住狗，徵求每月助養（您認我養）"):
        FIXED.pop(k, None)
if OTHER:  # rabbits, birds, tortoises, horses ...
    FIXED.update({
        "公": ["公", "Male", "オス", "Männlich", "Mâle", "Samiec", "Macho", "Maschio"],
        "母": ["母", "Female", "メス", "Weiblich", "Femelle", "Samica", "Hembra", "Femmina"],
        "公（已結紮）": ["公（已結紮）", "Male (neutered)", "オス（去勢済み）", "Männlich (kastriert)", "Mâle (castré)",
                    "Samiec (wykastrowany)", "Macho (castrado)", "Maschio (castrato)"],
        "母（已結紮）": ["母（已結紮）", "Female (spayed)", "メス（避妊済み）", "Weiblich (kastriert)", "Femelle (stérilisée)",
                    "Samica (wysterylizowana)", "Hembra (esterilizada)", "Femmina (sterilizzata)"],
        "成年": ["成年", "Adult", "成体", "Erwachsen", "Adulte", "Dorosły", "Adulto", "Adulto"],
        "幼年": ["幼年", "Young", "子ども", "Jungtier", "Jeune", "Młody", "Cría", "Cucciolo"],
        "年輕": ["年輕", "Young", "若い", "Jung", "Jeune", "Młody", "Joven", "Giovane"],
        "老年": ["老年", "Senior", "シニア", "Senior", "Senior", "Senior", "Mayor", "Anziano"],
    })
    for k in ("成犬", "幼犬", "老犬", "青年犬", "混種犬", "園區長住狗，徵求每月助養（您認我養）"):
        FIXED.pop(k, None)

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
CAT_BREEDS = [
    ["混種", "Mixed breed", "ミックス", "Mischling", "Croisé", "Mieszaniec", "Mestizo", "Meticcio",
     "Mixed", "Mix", "米克斯", "混種貓", "雑種", "雑種（ミックス）", "雑種（ミックス猫）", "ミックス猫", "MIX", "未標示混種"],
    ["家貓短毛", "Domestic Shorthair", "ドメスティック・ショートヘア", "Hauskatze (Kurzhaar)", "Chat domestique à poil court",
     "Kot domowy krótkowłosy", "Doméstico de pelo corto", "Domestico a pelo corto", "Domestic Short Hair", "Domestic Short-hair",
     "Domestic Sh", "DSH", "Hauskatze", "Europees korthaar huiskat", "Korthaar", "短毛"],
    ["家貓中長毛", "Domestic Medium Hair", "ドメスティック・ミディアムヘア", "Hauskatze (Halblanghaar)",
     "Chat domestique à poil mi-long", "Kot domowy półdługowłosy", "Doméstico de pelo semilargo",
     "Domestico a pelo semilungo", "Domestic Mediumhair", "Domestic Medium-hair", "Domestic Mh", "DMH"],
    ["家貓長毛", "Domestic Longhair", "ドメスティック・ロングヘア", "Hauskatze (Langhaar)", "Chat domestique à poil long",
     "Kot domowy długowłosy", "Doméstico de pelo largo", "Domestico a pelo lungo", "Domestic Long Hair",
     "Domestic Long-hair", "Domestic Lh", "DLH", "長毛"],
    ["歐洲短毛貓", "European Shorthair", "ヨーロピアン・ショートヘア", "Europäisch Kurzhaar", "Européen", "Kot europejski",
     "Europeo de pelo corto", "Europeo", "EKH", "Europäische Kurzhaar", "Europäische Hauskatze", "Europese korthaar",
     "Européen à poil court", "Europejska", "Europejski", "Común Europeo", "Comun Europeo", "Común europeo", "Européenne"],
    ["美國短毛貓", "American Shorthair", "アメリカン・ショートヘア", "American Shorthair", "American Shorthair",
     "Amerykański krótkowłosy", "Americano de pelo corto", "American Shorthair", "アメリカンショートヘア", "美短"],
    ["英國短毛貓", "British Shorthair", "ブリティッシュ・ショートヘア", "Britisch Kurzhaar", "British Shorthair",
     "Kot brytyjski krótkowłosy", "Británico de pelo corto", "British Shorthair", "BKH", "英短", "ブリティッシュショートヘア"],
    ["異國短毛貓", "Exotic Shorthair", "エキゾチック・ショートヘア", "Exotic Shorthair", "Exotic Shorthair", "Egzotyczny krótkowłosy",
     "Exótico de pelo corto", "Exotic Shorthair", "Exotic", "エキゾチックショートヘア"],
    ["暹羅貓", "Siamese", "シャム", "Siamkatze", "Siamois", "Kot syjamski", "Siamés", "Siamese", "Siam", "シャム猫"],
    ["波斯貓", "Persian", "ペルシャ", "Perserkatze", "Persan", "Kot perski", "Persa", "Persiano", "Perser", "ペルシャ猫"],
    ["緬因貓", "Maine Coon", "メイン・クーン", "Maine Coon", "Maine Coon", "Maine Coon", "Maine Coon", "Maine Coon", "メインクーン"],
    ["布偶貓", "Ragdoll", "ラグドール", "Ragdoll", "Ragdoll", "Ragdoll", "Ragdoll", "Ragdoll"],
    ["孟加拉貓", "Bengal", "ベンガル", "Bengalkatze", "Bengal", "Kot bengalski", "Bengalí", "Bengala", "Bengale"],
    ["蘇格蘭摺耳貓", "Scottish Fold", "スコティッシュ・フォールド", "Scottish Fold", "Scottish Fold", "Szkocki zwisłouchy",
     "Scottish Fold", "Scottish Fold", "スコティッシュフォールド", "摺耳貓"],
    ["俄羅斯藍貓", "Russian Blue", "ロシアンブルー", "Russisch Blau", "Bleu russe", "Kot rosyjski niebieski", "Azul ruso",
     "Blu di Russia"],
    ["挪威森林貓", "Norwegian Forest Cat", "ノルウェージャン・フォレスト・キャット", "Norwegische Waldkatze", "Chat des forêts norvégiennes",
     "Kot norweski leśny", "Bosque de Noruega", "Gatto delle foreste norvegesi", "ノルウェージャンフォレストキャット", "Norvégien"],
    ["西伯利亞貓", "Siberian", "サイベリアン", "Sibirische Katze", "Sibérien", "Kot syberyjski", "Siberiano", "Siberiano"],
    ["曼赤肯貓", "Munchkin", "マンチカン", "Munchkin", "Munchkin", "Munchkin", "Munchkin", "Munchkin", "曼赤肯"],
    ["安哥拉貓", "Turkish Angora", "ターキッシュ・アンゴラ", "Türkisch Angora", "Angora turc", "Angora turecka",
     "Angora turco", "Angora turco", "Angora"],
    ["緬甸貓", "Burmese", "バーミーズ", "Burma-Katze", "Burmese", "Kot burmański", "Burmés", "Burmese"],
    ["伯曼貓", "Birman", "バーマン", "Heilige Birma", "Sacré de Birmanie", "Kot birmański", "Sagrado de Birmania", "Sacro di Birmania"],
    ["雪鞋貓", "Snowshoe", "スノーシュー", "Snowshoe", "Snowshoe", "Snowshoe", "Snowshoe", "Snowshoe"],
    ["東奇尼貓", "Tonkinese", "トンキニーズ", "Tonkanese", "Tonkinois", "Kot tonkijski", "Tonkinés", "Tonkinese"],
    ["無毛貓（斯芬克斯）", "Sphynx", "スフィンクス", "Sphynx", "Sphynx", "Sfinks", "Sphynx", "Sphynx"],
    ["阿比西尼亞貓", "Abyssinian", "アビシニアン", "Abessinier", "Abyssin", "Kot abisyński", "Abisinio", "Abissino"],
    ["孟買貓", "Bombay", "ボンベイ", "Bombay", "Bombay", "Bombay", "Bombay", "Bombay"],
]
# rabbit breeds and the species of birds and reptiles that the sources write most often
OTHER_BREEDS = [
    ["荷蘭侏儒兔", "Netherland Dwarf", "ネザーランドドワーフ", "Farbenzwerg", "Nain de couleur", "Karzełek", "Enano holandés", "Nano colorato"],
    ["侏儒兔", "Dwarf rabbit", "小型ウサギ", "Zwergkaninchen", "Lapin nain", "Królik miniaturka", "Conejo enano", "Coniglio nano", "Nain", "Miniaturka"],
    ["垂耳兔", "Lop", "ロップイヤー", "Widderkaninchen", "Bélier", "Baran", "Belier", "Ariete", "Widder", "Lapin bélier", "Lop Eared", "Belier Lop",
     "うさぎ（ロップイヤー）"],
    ["迷你垂耳兔", "Mini Lop", "ミニロップ", "Zwergwidder", "Nain bélier", "Baranek", "Mini lop", "Ariete nano", "Holland Lop"],
    ["獅子兔", "Lionhead", "ライオンラビット", "Löwenkopfkaninchen", "Tête de lion", "Lewek", "Cabeza de león", "Testa di leone", "Löwenköpfchen",
     "Lapin tête de lion", "Tete de lion", "獅子兔系"],
    ["安哥拉兔", "Angora", "アンゴラ", "Angorakaninchen", "Angora", "Angora", "Angora", "Angora", "Angora-English", "English Angora", "Angora anglais"],
    ["侏儒安哥拉兔", "Dwarf Angora", "ドワーフアンゴラ", "Zwergangora", "Nain angora", "Angora miniaturowa", "Angora enano", "Angora nano"],
    ["雷克斯兔", "Rex", "レッキス", "Rexkaninchen", "Rex", "Rex", "Rex", "Rex", "Kaninchen, Rex"],
    ["迷你雷克斯兔", "Mini Rex", "ミニレッキス", "Zwergrex", "Nain rex", "Mini rex", "Mini rex", "Mini rex"],
    ["法蘭德斯巨兔", "Flemish Giant", "フレミッシュジャイアント", "Deutsche Riesen", "Géant des Flandres", "Olbrzym belgijski", "Gigante de Flandes",
     "Gigante delle Fiandre", "Riesenkaninchen"],
    ["花巨兔", "Checkered Giant", "チェッカードジャイアント", "Deutsche Riesenschecken", "Géant papillon français", "Olbrzym srokacz", "Gigante mariposa",
     "Gigante pezzata", "Geant papillon francais"],
    ["紐西蘭兔", "New Zealand rabbit", "ニュージーランドホワイト", "Neuseeländer", "Néo-Zélandais", "Nowozelandzki", "Neozelandés", "Nuova Zelanda",
     "New Zealand", "New Zealand,New Zealand", "New Zealand White", "紐西蘭大白兔", "紐西蘭白兔"],
    ["道奇兔", "Dutch rabbit", "ダッチ", "Holländer", "Hollandais", "Holenderski", "Holandés", "Olandese", "Dutch"],
    ["斑點兔", "English Spot", "イングリッシュスポット", "Englische Schecke", "Lapin tacheté anglais", "Angielski srokacz", "Mariposa inglés", "Pezzata inglese"],
    ["白兔", "White rabbit", "白うさぎ", "Weißes Kaninchen", "Lapin blanc", "Biały królik", "Conejo blanco", "Coniglio bianco"],
    ["黑兔", "Black rabbit", "黒うさぎ", "Schwarzes Kaninchen", "Lapin noir", "Czarny królik", "Conejo negro", "Coniglio nero"],
    ["勃根地黃兔", "Burgundy Fawn", "ブルゴーニュ・フォーン", "Burgunder", "Fauve de Bourgogne", "Burgundzki", "Leonado de Borgoña", "Fulva di Borgogna"],
    ["比利時野兔", "Belgian Hare", "ベルジアンヘア", "Hasenkaninchen", "Lièvre belge", "Zajęczak", "Liebre belga", "Lepre belga"],
    ["虎皮鸚鵡", "Budgerigar", "セキセイインコ", "Wellensittich", "Perruche ondulée", "Papużka falista", "Periquito", "Cocorita", "Wellensittiche", "Budgie"],
    ["玄鳳鸚鵡", "Cockatiel", "オカメインコ", "Nymphensittich", "Calopsitte", "Nimfa", "Ninfa", "Calopsite", "Nymphensittiche"],
    ["愛情鳥", "Lovebird", "ラブバード", "Agaporniden", "Inséparable", "Nierozłączka", "Agapornis", "Inseparabile", "Agapornid", "Lovebird,Lovebird",
     "Peach-faced Lovebird", "コザクラインコ", "ボタンインコ"],
    ["環頸鸚鵡", "Rose-ringed Parakeet", "ワカケホンセイインコ", "Halsbandsittich", "Perruche à collier", "Aleksandretta obrożna", "Cotorra de Kramer",
     "Parrocchetto dal collare", "Ringneck", "Indian Ringneck"],
    ["非洲灰鸚鵡", "African Grey", "ヨウム", "Graupapagei", "Gris du Gabon", "Żako", "Loro gris africano", "Pappagallo cenerino", "Congo African Grey"],
    ["亞馬遜鸚鵡", "Amazon parrot", "ボウシインコ", "Amazone", "Amazone", "Amazonka", "Amazona", "Amazzone", "Amazonen", "Amazon"],
    ["鳳頭鸚鵡", "Cockatoo", "オウム", "Kakadu", "Cacatoès", "Kakadu", "Cacatúa", "Cacatua"],
    ["金剛鸚鵡", "Macaw", "コンゴウインコ", "Ara", "Ara", "Ara", "Guacamayo", "Ara"],
    ["和尚鸚鵡", "Quaker Parakeet", "オキナインコ", "Mönchssittich", "Conure veuve", "Mnicha nizinna", "Cotorra argentina", "Parrocchetto monaco",
     "Monk Parakeet"],
    ["錐尾鸚鵡", "Conure", "コニュア", "Keilschwanzsittich", "Conure", "Konura", "Conuro", "Conuro"],
    ["太平洋鸚鵡", "Parrotlet", "マメルリハ", "Sperlingspapagei", "Toui", "Wróbliczka", "Forpus", "Forpus"],
    ["折衷鸚鵡", "Eclectus parrot", "オオハナインコ", "Edelpapagei", "Grand éclectus", "Lora wielka", "Loro ecléctico", "Eclettico", "Eclectus"],
    ["凱克鸚鵡", "Caique", "シロハラインコ・ズグロシロハラインコ", "Weißbauchpapagei", "Caïque", "Kaik", "Caique", "Caicco"],
    ["金絲雀", "Canary", "カナリア", "Kanarienvogel", "Canari", "Kanarek", "Canario", "Canarino", "Kanarien Vögel"],
    ["斑胸草雀", "Zebra finch", "キンカチョウ", "Zebrafink", "Diamant mandarin", "Zeberka", "Diamante mandarín", "Diamantino mandarino", "Zebrafinken"],
    ["陸龜", "Tortoise", "リクガメ", "Landschildkröte", "Tortue terrestre", "Żółw lądowy", "Tortuga de tierra", "Testuggine"],
    ["赫曼陸龜", "Hermann’s tortoise", "ヘルマンリクガメ", "Griechische Landschildkröte", "Tortue d’Hermann", "Żółw grecki", "Tortuga mediterránea",
     "Testuggine di Hermann"],
    ["水龜", "Water turtle", "水棲ガメ", "Wasserschildkröte", "Tortue aquatique", "Żółw wodny", "Tortuga de agua", "Tartaruga d’acqua"],
    ["紅耳龜", "Red-eared slider", "ミシシッピアカミミガメ", "Rotwangen-Schmuckschildkröte", "Tortue de Floride", "Żółw czerwonolicy", "Galápago de Florida",
     "Tartaruga dalle orecchie rosse", "Turtle / Redeared Slider", "Redeared Slider"],
    ["玉米蛇", "Corn snake", "コーンスネーク", "Kornnatter", "Serpent des blés", "Wąż zbożowy", "Serpiente del maíz", "Serpente del grano"],
    ["球蟒", "Ball python", "ボールパイソン", "Königspython", "Python royal", "Pyton królewski", "Pitón real", "Pitone reale"],
    ["紅尾蚺", "Boa constrictor", "ボアコンストリクター", "Boa constrictor", "Boa constricteur", "Boa dusiciel", "Boa constrictora", "Boa constrictor"],
]
CAT_BREEDS[1] += ["Poils courts", "Chat domestique"]
CAT_BREEDS[3] += ["Poils longs"]
BREEDS[0] += ["Chien croise", "Chien croisé", "Chien croisé petit", "Chien croisé moyen", "Chien croisé grand"]
more_breeds.add(BREEDS, more_breeds.DOGS, more_breeds.DOG_WORDS)
if CAT:
    BREEDS = CAT_BREEDS
    more_breeds.add(BREEDS, more_breeds.CATS, more_breeds.CAT_WORDS)
if OTHER:  # many sources write only the kind where the breed stands: "Rabbit", "Kaninchen", "Cochon d'Inde"
    BREEDS = [BREEDS[0]] + [names + sorted({part for n in names for part in re.split(r"\s*(?:/|・|、)\s*", n) if len(part) > 1} - set(names))
                            for kind, (_, names, _) in KINDS.items() if kind not in ("other", "farm", "small")]
    BREEDS[0] = BREEDS[0] + ["混種兔", "混種家兔", "混種米克斯", "米克斯"]
    BREEDS += OTHER_BREEDS
MIX = re.compile(r"^(.+?)[\s\-・]*(?:\(mix\)|mix(?:ed)?|mischling|ミックス|混種|混|\b(?:crois[ée]e?|kruising|cross|cruzad[oa]|x))$", re.I)
MIX_FIRST = re.compile(r"^(?:mix|x|cross|crois[ée]e?|cruce(?: de)?|mestiz[oa](?: de)?|cruzad[oa](?: de| con)?|kruising)[\s\-]+(.+)$", re.I)  # "Mix husky"
MIX_FMT = ["{}混種", "{} mix", "{}ミックス", "{}-Mix", "{} croisé", "{} (mieszaniec)", "{} (mestizo)", "{} (meticcio)"]


def _key(s):
    return re.sub(r"[\s.\-・'’()（）]+", "", s).lower()


BREED_KEY = {}
for row in BREEDS:
    for name in row:
        BREED_KEY.setdefault(_key(name), row[:8])


def breed_rows(text):
    """The breeds that a text names, from the table, and whether the animal is a mix: "Labrador Retriever, Basset Hound" -> two
    rows, True. No rows when a part of the text is not in the table."""
    t = text.strip()
    row = BREED_KEY.get(_key(t))
    if row:
        return [row], row[1] == "Mixed breed"
    m = MIX.match(t) or MIX_FIRST.match(t)
    base = BREED_KEY.get(_key(m.group(1))) if m else None
    if base and base[1] != "Mixed breed":
        return [base], True
    parts = [p for p in re.split(r"\s*[,/×]\s*|\s+(?:x|crois[ée]e?)\s+", t, flags=re.I) if p]
    if not 2 <= len(parts) <= 3:
        return [], False
    rows = []
    for p in parts:
        found, _ = breed_rows(p)
        if len(found) != 1:
            return [], False
        rows += [r for r in found if r[1] != "Mixed breed" and r not in rows]
    return rows or [BREED_KEY[_key("Mixed breed")]], True


def breed_names(text):
    """The breed in every page language, or None if the breed is not in the table."""
    rows, mix = breed_rows(text)
    if len(rows) == 1:
        return [MIX_FMT[i].format(rows[0][i]) for i in range(8)] if mix and rows[0][1] != "Mixed breed" else rows[0]
    if rows:
        return [" × ".join(r[i] for r in rows) for i in range(8)]
    if OTHER:  # "Cockatiel – Pied", "Umbrella Cockatoo": the species in every language, the variety as the shelter wrote it
        m = re.fullmatch(r"(.+?) – (.+)", text.strip()) or re.fullmatch(r"([A-Z][\w&'’\- ]+?) ((?:African )?[A-Z][a-z]+)", text.strip())
        base = m and (BREED_KEY.get(_key(m.group(1))) or BREED_KEY.get(_key(m.group(2))))
        if base and base[1] != "Mixed breed":
            sort = m.group(2) if BREED_KEY.get(_key(m.group(1))) else m.group(1)
            return [f"{x}（{sort}）" if i in (0, 2) else text if i == 1 else f"{x} ({sort})" for i, x in enumerate(base[:8])]
    return None


GROUPS = ("Molosser", "Hound", "Ratter", "Shepherd", "Griffon", "Laika", "Braque", "Livestock Guardian Dog", "Terrier", "Spaniel", "Cattle Dog")


def breed_info(text):
    """(standard English breed name or "", mix: True / False / None when unknown), from the table above."""
    t = (text or "").strip()
    if not t or t == "未標示":
        return "", None
    rows, mix = breed_rows(t)
    if rows:  # of two breeds the one that says more: "Molosser x Labrador" -> Labrador Retriever
        name = next((r[1] for r in rows if r[1] not in GROUPS), rows[0][1])
        return ("" if name == "Mixed breed" else name), mix
    if MIX.match(t):
        return "", True
    if re.search(r"mix|cross|混|ミックス|雑種|mischling|croisé|meticcio|mestizo|mieszaniec", t, re.I):
        return "", True
    return "", None


AGE = re.compile(r"^(?:約)?(?:(\d+)歲)?(?:(\d+)個月)?$")
BAD = re.compile(r"([^\W\d_]{1,6}?)\1{3,}")  # the same letters repeated: a broken translation


STOP = {  # common short words; the language with the most of them wins (latin letters only)
    "de": "der die das und ist ein eine nicht mit für sie er auf auch sehr hund hündin rüde jahre alt bei noch "
          "sich wir uns zu von den dem des im ins zum zur aber",
    "fr": "le la les et est un une pas avec pour il elle chien chienne ans très des du au aux sur dans son sa "
          "ses qui que mais tout",
    "pl": "i w nie się jest na z do że pies suczka lat jak bardzo to jego jej ma oraz już ale dla po od",
    "es": "el la los las y es un una no con para perro perra años muy del al por se su sus pero también",
    "it": "il lo la gli le e è un una non con per cane cagna anni molto del della dei al alla si sono ma anche",
    "nl": "de het een en is niet met voor hond jaar van op ze hij zijn ook maar bij",
    "pt": "o a os as e é um uma não com para cão cadela anos muito do da dos das no na se mas também",
    "cs": "a je se na v ve s z do pes fena let velmi to jeho její ale pro",
    "sv": "och är en ett inte med för hon han hund hane tik år mycket på att som har till av det den",
    "da": "og er en et ikke med for hun han hund hanhund tæve år meget på at som har til af det den",
    "hu": "és a az egy nem van kutya kan szuka nagyon is de már még ő hogy meg nagy kicsi éves",
    "en": "the and is a an not with for he she dog years very of to in on his her but also",
}
STOP = {k: set(v.split()) for k, v in STOP.items()}
MARKS = {"de": "äöüß", "fr": "çéèêëàâîïôûù", "pl": "ąćęłńśźż", "es": "ñ¿¡áíóú", "it": "àèìòù", "pt": "ãõçâêô",
         "cs": "ěščřžýůťď", "sv": "åäö", "da": "æøå", "hu": "őű"}


def detect(s):
    if re.search(r"[぀-ヿ]", s):
        return "ja"
    if re.search(r"[가-힣]", s):
        return "ko"
    if re.search(r"[㐀-鿿]", s):
        return "zh-TW"
    words = re.findall(r"[^\W\d_]+", s.lower())
    if not words:
        return "en"
    score = {k: sum(1 for w in words if w in v) for k, v in STOP.items()}
    for k, marks in MARKS.items():
        score[k] += sum(0.5 for ch in s.lower() if ch in marks)
    best = max(score, key=score.get)
    return best if score[best] > score["en"] else "en"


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
                if field == "age" and AGE.match(re.sub(r"\s+", "", v)):
                    continue  # ages like 2歲3個月 are written out by the page itself
                for part in v.split("｜"):
                    part = part.strip()
                    if part and not re.fullmatch(r"[\d\s.,:/()\-–+%$€£¥]+", part):
                        texts.add(part[:300])
    texts |= readme_texts()
    return texts, breeds


# The sources page shows parts of README.md (the project description on GitHub). These rules must stay the
# same as readmeBlocks()/readmeParts()/inline() in docs/index.html, so the page finds the translations.
README = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", *(["docs", "README.cat.md"] if CAT else ["docs", "README.other.md"] if OTHER else ["README.md"]))
LINK = re.compile(r"(https?://[^\s（）()，。]+|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")


def readme_blocks(lines):
    out, para = [], ""
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("|"):
            if para:
                out.append(("p", para))
            para = ""
            continue
        m, li = re.match(r"^#\s+(.*)$", line), re.match(r"^(?:-|\d+\.)\s+(.*)$", line)
        if m or li:
            if para:
                out.append(("p", para))
            para = ""
            out.append(("h" if m else "li", (m or li).group(1).strip()))
            continue
        para += line
    if para:
        out.append(("p", para))
    return out


def readme_texts():
    """Texts of the README parts shown on the sources page: the opening part and the 資料來源 section."""
    try:
        lines = open(README, encoding="utf-8").read().replace("\r", "").split("\n")
    except OSError:
        return set()
    parts, cur = {"intro": [], "sources": []}, "intro"
    for line in lines:
        if line.startswith("## "):
            cur = "sources" if line[3:].strip() == "資料來源" else None
            continue
        if cur:
            parts[cur].append(line)
    out = set()
    for block_lines in parts.values():
        for _, text in readme_blocks(block_lines):
            for i, piece in enumerate(LINK.split(text)):
                piece = piece.strip()
                if i % 2 == 0 and re.search(r"[^\W\d_]", piece):
                    out.add(piece)
    return out


SENT = re.compile(r"(?<=[.!?。！？…])\s+|(?<=[。！？])")
WORD = re.compile(r"(?<![A-Za-z'’])[A-Za-z]+")  # a word; the "s" of "Pup's" is not a word of its own


def sentences(text):
    """Split text into sentences, as the model translates one sentence at a time best. Tiny pieces stay joined."""
    out = []
    for part in SENT.split(text):
        part = part.strip()
        if not part:
            continue
        if out and len(part) < 5:
            out[-1] += ("" if re.search(r"[。！？]$", out[-1]) else " ") + part
        else:
            out.append(part)
    return out or [text]


def fix_case(text, freq):
    """freq(word) -> how likely the model finds this spelling (higher = more usual)."""
    return _fix_case(text, freq)


def _fix_case(text, freq):
    """Headlines Written Like This or in CAPITALS translate badly: the model takes the words for names.
    Each capitalised word gets the spelling the model saw most often in its own training data
    (its word list keeps a score per spelling), so ordinary words become lower case and names stay."""
    words = WORD.findall(text)
    if len(words) < 3:
        return text
    capital = sum(1 for w in words if w[0].isupper())
    shouting = [w for w in words if len(w) > 1 and w.isupper()]
    if capital / len(words) < 0.6 and not shouting:
        return text  # an ordinary sentence: leave it as written

    def best(m):
        w = m.group(0)
        if w == "I" or not w[0].isupper():
            return w
        choices = [w.lower(), w[0] + w[1:].lower()]
        if w.isupper() and len(w) <= 4:
            choices.append(w)  # short capitals may be abbreviations (UK, ICU)
        return max(choices, key=freq)  # first wins a tie: lower case

    out = WORD.sub(best, text)
    return re.sub(r"(^|[.!?:;…]\s+|\s[-–]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), out)


class Engine:
    """quickmt models: free, open (CC BY 4.0), already in CTranslate2 form, one model per language pair.
    Downloaded once from Hugging Face and kept between runs by the workflow cache."""
    HUB = "https://huggingface.co"

    def __init__(self):
        self.loaded = {}
        self.cc = {}

    def _download(self, key, home):
        repo = f"quickmt/quickmt-{key}"
        r = requests.get(f"{self.HUB}/api/models/{repo}", headers=UA, timeout=60)
        r.raise_for_status()
        names = [x["rfilename"] for x in r.json().get("siblings", [])]
        need = [n for n in names if "/" not in n and not re.match(r"(eole|README|\.)", n, re.I)]
        if "model.bin" not in need:
            raise RuntimeError(f"{repo}: no model.bin among {names[:20]}")
        part = home + ".part"
        shutil.rmtree(part, ignore_errors=True)
        os.makedirs(part)
        for n in need:
            with requests.get(f"{self.HUB}/{repo}/resolve/main/{n}", headers=UA, timeout=900, stream=True) as resp:
                resp.raise_for_status()
                with open(os.path.join(part, n), "wb") as fh:
                    for block in resp.iter_content(1 << 20):
                        fh.write(block)
        shutil.rmtree(home, ignore_errors=True)
        os.replace(part, home)

    def load(self, src, dst):
        key = f"{src}-{dst}"
        if key in self.loaded:
            return self.loaded[key]
        import ctranslate2
        import sentencepiece
        home = os.path.join(MODELS, key)
        if not os.path.exists(os.path.join(home, "model.bin")):
            os.makedirs(MODELS, exist_ok=True)
            t = time.time()
            self._download(key, home)
            print(f"  model {key} downloaded ({time.time() - t:.0f}s)", flush=True)
            open(os.path.join(MODELS, ".new"), "w").close()  # tells the workflow to save the models
        joint = os.path.join(home, "joint.spm.model")
        src_sp = sentencepiece.SentencePieceProcessor(model_file=joint if os.path.exists(joint) else os.path.join(home, "src.spm.model"))
        tgt_sp = sentencepiece.SentencePieceProcessor(model_file=joint if os.path.exists(joint) else os.path.join(home, "tgt.spm.model"))
        scores = {}

        def freq(word):
            if word not in scores:
                scores[word] = sum(src_sp.get_score(i) for i in src_sp.encode(word))
            return scores[word]

        latin = [[tgt_sp.id_to_piece(i)] for i in range(tgt_sp.get_piece_size())
                 if re.search(r"[A-Za-z]", tgt_sp.id_to_piece(i))]
        translator = ctranslate2.Translator(home, device="cpu", compute_type="int8", inter_threads=1,
                                            intra_threads=os.cpu_count() or 2)
        self.loaded[key] = (translator, src_sp, tgt_sp, freq, latin)
        return self.loaded[key]

    def chinese(self, conv):
        if conv not in self.cc:
            from opencc import OpenCC
            self.cc[conv] = OpenCC(conv)
        return self.cc[conv]

    def translate(self, src, dst, texts):
        """src/dst are quickmt codes (en, zh, ja, de ...). Returns one translation per text, "" when it failed the checks."""
        if not texts:
            return []
        translator, src_sp, tgt_sp, freq, latin = self.load(src, dst)
        ids, sents = [], []
        keep = set()
        for i, t in enumerate(texts):
            if src == "en" and re.fullmatch(r"[A-Za-z][a-z]+|[A-Z]+", t.strip()) and freq(t.strip().lower()) < freq(t.strip()):
                keep.add(i)  # one word that is more likely a name (Bamse, Riya): not translated
                continue
            if src == "zh":
                t = self.chinese("t2s").convert(t)  # the Chinese model reads simplified characters
            for x in (sentences(t) if t.strip() else []):
                ids.append(i)
                sents.append(fix_case(x, freq) if src == "en" else x)

        def run(chunk, **kw):
            toks = [x + ["</s>"] for x in src_sp.encode(chunk, out_type=str)]
            res = translator.translate_batch(toks, beam_size=4, max_batch_size=32, max_decoding_length=256,
                                             disable_unk=True, **kw)
            return [tgt_sp.decode(r.hypotheses[0]) for r in res]

        done = []
        for i in range(0, len(sents), 64):
            done += run(sents[i:i + 64])
        if dst in ("zh", "ja"):
            # these models sometimes copy the English instead of translating it; such sentences are
            # translated again with letters A-Z switched off, so the model has to write Chinese or Japanese
            again = [k for k, (a, b) in enumerate(zip(sents, done)) if copied(a, b)]
            try:
                for i in range(0, len(again), 64):
                    part = again[i:i + 64]
                    for k, x in zip(part, run([sents[k] for k in part], suppress_sequences=latin)):
                        done[k] = x
                print(f"    {src}-{dst}: {len(again)} copied sentences translated again", flush=True)
            except Exception as e:  # keep the first result rather than lose the language
                print(f"    {src}-{dst}: second try failed: {type(e).__name__}: {str(e)[:200]}", flush=True)
        # sometimes a model does not find the end of a sentence and says one word over and over ("影片 影片 影片 ..."); such a
        # sentence is translated again with repeating switched off, and what still repeats is cut
        again = [k for k, (a, b) in enumerate(zip(sents, done)) if loops(a, b)]
        try:
            for i in range(0, len(again), 64):
                part = again[i:i + 64]
                for k, x in zip(part, run([sents[k] for k in part], no_repeat_ngram_size=3, repetition_penalty=1.2)):
                    if x.strip() and not (dst in ("zh", "ja") and copied(sents[k], x)):
                        done[k] = x
            if again:
                print(f"    {src}-{dst}: {len(again)} sentences that repeated one word translated again", flush=True)
        except Exception as e:
            print(f"    {src}-{dst}: try without repeating failed: {type(e).__name__}: {str(e)[:200]}", flush=True)
        for k in again:
            done[k] = unloop(sents[k], done[k])
        done = [no_rows(a, b) for a, b in zip(sents, done)]
        joiner = "" if dst in ("zh", "ja") else " "
        out = [""] * len(texts)
        for i, x in zip(ids, done):
            x = x.strip()
            out[i] = (out[i] + joiner + x) if out[i] else x
        if dst == "zh":
            out = [self.chinese("s2twp").convert(x) for x in out]  # Taiwan characters and wording
        for i in keep:
            out[i] = texts[i]
        return [x if ok(t, x) else "" for t, x in zip(texts, out)]


def copied(src, out):
    """True when the output repeats three or more words of the English source in a row."""
    a = [w.lower() for w in re.findall(r"[A-Za-z]+", src)]
    b = [w.lower() for w in re.findall(r"[A-Za-z]+", out)]
    n = min(3, len(a))
    if n == 0 or len(b) < n:
        return False
    grams = {tuple(a[i:i + n]) for i in range(len(a) - n + 1)}
    return any(tuple(b[i:i + n]) in grams for i in range(len(b) - n + 1))


_SEP = r"[\s,，、。.·・|｜!！?？'’\"“”:：;；/‹›–—-]*"
_CJK = r"\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3"
# a word said four times or more, a phrase of 8 letters or more said three times or more; in Chinese and Japanese there
# need not be a space between them
LOOPS = [re.compile(rf"(?<![^\W\d_])((?=[\w ]*[^\W\d_])[^\W_][^\n]{{0,20}}?)(?:{_SEP}\1){{3,}}(?![^\W\d_])", re.I),
         re.compile(rf"(?<![^\W\d_])([^\W\d_][^\n]{{7,80}}?)(?:{_SEP}\1){{2,}}(?![^\W\d_])", re.I),
         re.compile(rf"([{_CJK}][^\n]{{0,20}}?)(?:{_SEP}\1){{3,}}"),
         re.compile(rf"([{_CJK}][^\n]{{7,80}}?)(?:{_SEP}\1){{2,}}")]


def loops(src, out):
    """True when the translation repeats a word or phrase over and over, and the text itself does not."""
    return any(rx.search(out or "") for rx in LOOPS) and not any(rx.search(src or "") for rx in LOOPS)


def unloop(src, out):
    """The translation up to the place where it begins to repeat itself; "" when that is only a small part of the text."""
    if not loops(src, out):
        return out
    cut = out[:min(m.start() for rx in LOOPS for m in [rx.search(out)] if m)]
    cut = re.sub(r"\s*[(（\[【][^)）\]】]{0,12}$", "", cut).strip(" ,，、·・|｜:：;；/‹›–—-")
    return cut if len(re.findall(r"[^\W\d_]", cut)) >= len(re.findall(r"[^\W\d_]", src)) * (0.12 if re.search(f"[{_CJK}]", cut) else 0.35) else ""


# the same fault with one sign, mostly at the end of a sentence: "。 。 。 。 。", "↓ ↓ ↓ ↓ ↓"
ROW = re.compile(r"\s*([^\w\s])(?:\s*\1){3,}")


def no_rows(src, out):
    """The translation without rows of one sign that the text itself does not have; a mark that ends a sentence stays once."""
    own = {m.group(1) for m in ROW.finditer(src or "")}

    def one(m):
        row, sign = re.sub(r"\s+", "", m.group(0)), m.group(1)
        if sign in own or (sign == "." and len(row) <= 6 and row in m.group(0)):  # "!!!!" in the text; an ordinary "......"
            return row[:6]
        return sign if sign in "。.!?！？" else ""
    if not out or not ROW.search(out):
        return out
    return re.sub(r"(?:\s*[.,。、，])+\s*。", "。", ROW.sub(one, out)).strip()


def ok(src, out):
    """Reject output that is empty, far longer than the source, or repeats itself."""
    if not out or len(out) > 6 * len(src) + 20:
        return False
    return not BAD.search(out) or bool(BAD.search(src))


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    cache_path = os.path.join(OUT, "cache4.json")  # notes only; breed names come from the table
    try:
        cache = json.load(open(cache_path, encoding="utf-8"))
    except Exception:
        cache = {}
    texts, breeds = collect()
    repaired = 0
    for t, v in cache.items():  # kept translations that repeat a word are cut at once and translated again when there is time
        for lang in LANGS:
            if v.get(lang) and v[lang] != t:
                v[lang] = no_rows(t, v[lang])
            if v.get(lang) and v[lang] != t and loops(t, v[lang]):
                v[lang] = unloop(t, v[lang])
                v["redo"] = sorted(set(v.get("redo", [])) | {lang})
                repaired += 1
        if "en" in v.get("redo", ()):  # every other language was translated from the English one
            v["redo"] = [x for x in LANGS if x != detect(t)]
    if repaired:
        print(f"{repaired} kept translations repeated a word: cut, to be translated again", flush=True)
    todo = sorted(t for t in texts if t not in FIXED and (any(l not in cache.get(t, {}) for l in LANGS) or cache[t].get("redo")))
    todo.sort(key=lambda t: t in cache)  # text never translated first
    print(f"{len(texts)} texts, {len(todo)} need translation", flush=True)
    def missing(t, lang):
        return lang not in cache.get(t, {}) or lang in cache[t].get("redo", ())

    def keep_new(ask, lang, res):
        for t, x in zip(ask, res):
            v = cache.setdefault(t, {})
            v[lang] = x or v.get(lang, "")
            if lang in v.get("redo", ()):
                v["redo"] = [y for y in v["redo"] if y != lang]
                if not v["redo"]:
                    del v["redo"]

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
                try:
                    if src != "en":
                        ask = [t for t in batch if missing(t, "en")]
                        keep_new(ask, "en", eng.translate(CODE[src], "en", ask))
                except Exception as e:  # no model for this language: leave its text as written, go on with the rest
                    print(f"  {src} -> en skipped: {type(e).__name__}: {str(e)[:200]}", flush=True)
                    break
                for t in batch:
                    cache.setdefault(t, {})[src] = t
                for lang in LANGS:
                    if lang in (src, "en") or lang in broken:
                        continue
                    if time.time() - t0 > TIME_LIMIT:
                        raise TimeoutError
                    ask = [t for t in batch if missing(t, lang)]
                    try:
                        keep_new(ask, lang, eng.translate("en", CODE[lang], [cache[t].get("en") or "" for t in ask]))
                    except Exception as e:  # one bad model must not stop the other languages
                        broken[lang] = f"{type(e).__name__}: {str(e)[:300]}"
                        print(f"  {lang} skipped: {broken[lang]}", flush=True)
                        continue
                done += len(batch)
                print(f"  {src}: {done}/{len(todo)} translated ({time.time() - t0:.0f}s)", flush=True)
    except TimeoutError:
        print("time limit reached; the rest is translated in the next run", flush=True)
    except Exception as e:
        print(f"translation stopped: {type(e).__name__}: {e}", flush=True)
    for t in todo[:4]:  # a few examples in the log, to check the quality by eye
        print("  example:", json.dumps({k: v for k, v in cache.get(t, {}).items()}, ensure_ascii=False)[:600], flush=True)
    # keep only text still in use, so the cache does not grow forever
    cache = {t: v for t, v in cache.items() if t in texts}
    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump(cache, fh, ensure_ascii=False, separators=(",", ":"))
    def tidy(x):
        return re.sub(r"\s+", " ", (x or "").replace("\u2581", " ")).strip()

    breed_rows = {b: breed_names(b) for b in breeds}
    print(f"{len(breeds)} breed names, {sum(1 for v in breed_rows.values() if v)} found in the table", flush=True)
    for old in ("cache.json", "cache2.json", "cache3.json"):  # earlier, weaker translations
        if os.path.exists(os.path.join(OUT, old)):
            os.remove(os.path.join(OUT, old))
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
