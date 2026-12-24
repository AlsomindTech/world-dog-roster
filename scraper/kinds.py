"""Which kind of animal a record of the third list (SPECIES=other) is about: rabbit, hamster, parrot, tortoise, horse ...

Shelters write the kind in their own language, as a word on the animal's card or page. KINDS gives, for every kind, its
group, its name in the page languages and the words the sources use for it. The order matters: where two words start at
the same place, the first kind in the table wins ("cochon d'Inde" is not a "cochon", "świnka morska" is not a "świnka").

Dogs and cats are not here: they have their own lists.
"""
import re

from bs4 import BeautifulSoup

LANGS = ["zh-TW", "en", "ja", "de", "fr", "pl", "es", "it"]  # the page languages, in the order of the names below

# kind: (group, names in LANGS order, words)
KINDS = {
    "guinea_pig": ("small", ["天竺鼠", "Guinea pig", "モルモット", "Meerschweinchen", "Cochon d’Inde", "Świnka morska", "Cobaya", "Cavia"],
                   r"guinea[\s-]*pigs?|meerschweinchen|cochons?\s+d.?\s?inde|\bcobayes?\b|\bcobayas?\b|\bcuy(?:es)?\b|"
                   r"conejillos?\s+de\s+indias|\bcavias?\b|\bcavy\b|\bcavies\b|porcellin\w*\s+d.?india|śwink\w*\s+morsk\w*|świnek\s+morsk\w*|"
                   r"kawi[ae]\b|\w*marsvin\w*|tengerimalac\w*|モルモット|기니피그|天竺鼠|豚鼠"),
    "gerbil": ("small", ["沙鼠", "Gerbil", "スナネズミ", "Rennmaus", "Gerbille", "Myszoskoczek", "Jerbo", "Gerbillo"],
               r"gerbils?\b|\w*rennm[aä]us\w*|gerbilles?|jerbos?\b|gerbill[oi]|myszoskocz\w*|woestijnrat\w*|ørkenrott\w*|スナネズミ|저빌|沙鼠"),
    "hamster": ("small", ["倉鼠", "Hamster", "ハムスター", "Hamster", "Hamster", "Chomik", "Hámster", "Criceto"],
                r"\w*h[aá]mster(?!k[äa]fig|rad)\w*|dsungar\w*|chomik\w*|hörcsög\w*|cricet[oi]\b|ハムスター|햄스터|倉鼠|黃金鼠|黄金鼠"),
    "chinchilla": ("small", ["絨鼠", "Chinchilla", "チンチラ", "Chinchilla", "Chinchilla", "Szynszyla", "Chinchilla", "Cincillà"],
                   r"chinchillas?|cincill[àa]\w*|szynszyl\w*|csincsill\w*|チンチラ|친칠라|絨鼠|毛絲鼠"),
    "degu": ("small", ["八齒鼠", "Degu", "デグー", "Degu", "Octodon", "Koszatniczka", "Degú", "Degu"],
             r"\bdeg[uú]s?\b|octodons?\b|koszatnicz\w*|\bdegoe\w*|デグー?|데구|八齒鼠|八齿鼠"),
    "ferret": ("small", ["雪貂", "Ferret", "フェレット", "Frettchen", "Furet", "Fretka", "Hurón", "Furetto"],
               r"ferrets?\b|\bfrett\w*|furets?\b|\bhur[oó]n(?:a|es|as)?\b|furett[oi]\b|fretk\w*|\bfret(?:ten)?\b|\bfritter?\b|"
               r"vadászgörény\w*|フェレット|페럿|雪貂"),
    "hedgehog": ("small", ["刺蝟", "Hedgehog", "ハリネズミ", "Igel", "Hérisson", "Jeż", "Erizo", "Riccio"],
                 r"hedgehogs?|\w*igel\b|hérissons?|\berizos?\b|\bricci[oi]?\b|\bjeż\w*|\begels?\b|pindsvin\w*|igelkott\w*|"
                 r"ハリネズミ|고슴도치|刺蝟|刺猬"),
    "sugar_glider": ("small", ["蜜袋鼯", "Sugar glider", "フクロモモンガ", "Kurzkopfgleitbeutler", "Phalanger volant", "Lotopałanka",
                               "Petauro del azúcar", "Petauro dello zucchero"],
                     r"sugar\s*gliders?|\w*gleitbeutler|phalangers?\b|\bpetauro\w*|suikereekhoorn\w*|lotopałank\w*|モモンガ|"
                     r"슈가글라이더|蜜袋鼯"),
    "squirrel": ("small", ["松鼠", "Squirrel", "リス", "Hörnchen", "Écureuil", "Wiewiórka", "Ardilla", "Scoiattolo"],
                 r"squirrels?|chipmunks?|prairie\s+dogs?|\w*hörnchen|écureuils?|ardillas?|scoiattol\w*|wiewiór\w*|eekhoorn\w*|"
                 r"(?<![ァ-ヴー])リス(?![ァ-ヴー])|プレーリードッグ|다람쥐|松鼠"),
    "rabbit": ("small", ["兔子", "Rabbit", "うさぎ", "Kaninchen", "Lapin", "Królik", "Conejo", "Coniglio"],
               r"rabbits?|bunn(?:y|ies)|\blops?\b|\blop[\s-]?eared|lion[\s-]?head\w*|\bmini\s*rex\b|netherland\s+dwarf|jersey\s+wooly|"
               r"new\s+zealand\s+white|flemish\s+giant|checkered\s+giant|english\s+(?:angora|spot)|angora[-\s]*english|"
               r"\w*kaninchen\w*|\bhasen?\b|häsin\w*|\w*widder\b|löwenk[öo]pf\w*|deutsche\s+riesen?\b|lapins?\b|lapines?\b|lapereaux?|"
               r"lapinous?\b|nain\s+(?:b[ée]lier|de\s+couleur|angora|rex)|t[êe]te\s+de\s+lion|\bconej[oa]s?\b|conigli\w*|królik\w*|"
               r"królicz\w*|królin\w*|\w*konijn\w*|\w*kanin(?:er|en)?\b|nyúl\w*|nyuszi\w*|coelhos?\b|うさぎ|ウサギ|兎|ロップ|"
               r"ネザーランド|토끼|兔"),
    "rat": ("small", ["大鼠", "Rat", "ラット", "Ratte", "Rat", "Szczur", "Rata", "Ratto"],
            r"\brats?\b|\w*ratten?\b|\brat(?:je|jes)\b|\bratas?\b|\bratt[oi]\b|\bszczur\w*|\b(?:tam|farve)?rotter?\b|patkány\w*|ラット|寵物鼠|大鼠"),
    "mouse": ("small", ["小鼠", "Mouse", "マウス", "Maus", "Souris", "Mysz", "Ratón", "Topo"],
              r"\bmice\b|\bmouse\b|\b(?:farb|haus|stachel|zwerg|akazien|vielzitzen)?m[aä]use?\b|\bsouris\b|\brat[oó]n(?:es)?\b|"
              r"\btop(?:o|i|olin\w*)\b|\bmysz\w*|\bmui(?:s|zen)\b|\w*mus\b(?<!hippopotamus)|\begér\w*|ハツカネズミ|マウス|생쥐|小白鼠|白老鼠|小鼠"),
    "parrot": ("bird", ["鸚鵡", "Parrot / parakeet", "インコ・オウム", "Papagei / Sittich", "Perroquet / perruche", "Papuga",
                        "Loro / periquito", "Pappagallo"],
               r"parrots?\b|parrotlets?|parakeets?|budg(?:ie|erigar|ee|y)s?\b|cockatiels?|cockatoos?|macaws?|conures?|love\s?birds?|quakers?\b|"
               r"\bcaiques?\b|\blor(?:y|ies|ikeets?)\b|rosellas?\b|kakariki\w*|\bamazon(?:s|es?|en|a|as)?\b|eclectus|african\s+gr[ea]y|"
               r"\w*papagei\w*|\w*sittich\w*|\w*kakadus?\b|\w*brustaras?\b|\baras?\b|unzertrennlich\w*|agapornid\w*|agaponid\w*|agapornis|"
               r"perroquets?|perruches?|cacato[eè]s|inséparables?|calopsittes?|\bloros?\b|periquitos?|cotorras?|cacat[uú]as?|\bninfas?\b|"
               r"guacamay\w*|pappagall\w*|cocorit\w*|calopsit\w*|papu[gż]\w*|\bnimf[ay]\b|papegaai\w*|\w*parkiet\w*|\w*kaketoe\w*|"
               r"grijze\s+roodstaart\w*|\w*parakit\w*|undulat\w*|\w*papegøj\w*|papegoj\w*|papagáj\w*|\w*インコ|\w*オウム|ヨウム|"
               r"オオバタン|キバタン|\w*バタン\b|コカトゥー|앵무\w*|鸚鵡|玄鳳"),
    "songbird": ("bird", ["金絲雀、文鳥等小型鳥", "Canary / finch", "カナリア・文鳥", "Kanarienvogel / Fink", "Canari / mandarin",
                          "Kanarek / zeberka", "Canario / diamante", "Canarino / diamantino"],
                 r"canar(?:y|ies)\b|\bfinch(?:es)?\b|java\s+sparrows?|kanarienv\w*|\w*fink(?:en|es?)?\b|\bcanaris?\b|diamants?\s+mandarin\w*|"
                 r"canarios?\b|canarin\w*|kanarien\s+v[öo]gel|\w*aman?dines?n?\b|kanar(?:ek|k|ie)\w*|zeberk\w*|\w*vink(?:en)?\b|カナリア|文鳥|ブンチョウ|十姉妹|"
                 r"ジュウシマツ|キンカチョウ|コキンチョウ|카나리아|문조|金絲雀|白文鳥|十姊妹"),
    "pigeon": ("bird", ["鴿子", "Pigeon / dove", "ハト", "Taube", "Pigeon", "Gołąb", "Paloma", "Piccione"],
               r"pigeons?\b|\bdoves?\b|\w*tauben?\b|colombes?\b|tourterelles?|\bpalomas?\b|\btórtolas?\b|\bpiccion[ei]\b|tortor[ae]\b|"
               r"gołąb\w*|gołęb\w*|\w*dui(?:f|fje|ven)\b|\bdue\b|\w*duer\b|\w*brevdue\w*|ハト|鳩|비둘기|鴿"),
    "quail": ("bird", ["鵪鶉", "Quail", "ウズラ", "Wachtel", "Caille", "Przepiórka", "Codorniz", "Quaglia"],
              r"\bquails?\b|\w*wachteln?\b|\bcailles?\b|codorni\w*|quagli[ae]\b|przepiórk\w*|kwartel\w*|vagt(?:el|ler)\w*|ウズラ|메추라기|鵪鶉"),
    "chicken": ("bird", ["雞", "Chicken", "ニワトリ", "Huhn", "Poule / coq", "Kura / kogut", "Gallina / gallo", "Gallina / gallo"],
                r"\bchickens?\b|\bhens?\b|\broosters?\b|cockerels?|\bbantams?\b|\bsilkies?\b|\w*h[uü]hn(?:er)?\b|\bhahn\b|\bhähne\b|"
                r"\bhennen?\b|\bpoules?\b|\bcoqs?\b|\bgallin[ae]s?\b|\bgallos?\b|\bkur[ay]\b|kogut\w*|\w*kippen?\b|\bhaan\b|\bhanen\b|"
                r"\w*høns\b|\bhøner?\b|\bhøne\w*|\bhane\b|\btyúk\w*|ニワトリ|にわとり|鶏|チャボ|닭|雞"),
    "duck": ("bird", ["鴨", "Duck", "アヒル・カモ", "Ente", "Canard", "Kaczka", "Pato", "Anatra"],
             r"\bducks?\b|\bducklings?\b|\bmallards?\b|\b(?:warzen|lauf|haus|stock|moschus|zwerg)?enten?\b|\bcanards?\b|\bpatos?\b|"
             r"\banatr[ae]\b|kaczk\w*|kaczor\w*|\b\w*eend(?:en|je|jes)?\b|\bænder\b|moskus(?:and|ænder)|アヒル|カモ(?!シ)|오리|鴨"),
    "goose": ("bird", ["鵝", "Goose", "ガチョウ", "Gans", "Oie", "Gęś", "Ganso", "Oca"],
              r"\bgoose\b|\bgeese\b|\bgans\b|\bgänse\b|\boies?\b|\bgansos?\b|\boc(?:a|he)\b|\bgęś\w*|\bgęsi\w*|\bganzen\b|\bgås\b|\bgæs\b|"
              r"ガチョウ|거위|鵝"),
    "turtle": ("reptile", ["龜", "Turtle / tortoise", "カメ", "Schildkröte", "Tortue", "Żółw", "Tortuga", "Tartaruga"],
               r"turtles?\b|tortoises?|terrapins?|\bsliders?\b|\w*schildkröten?\b|tortues?\b|tortugas?|tartarug\w*|testuggin\w*|żółw\w*|"
               r"\w*schildpad\w*|\w*skildpadde\w*|teknős\w*|カメ(?!ラ|レ)|ガメ|亀|거북\w*|龜"),
    "snake": ("reptile", ["蛇", "Snake", "ヘビ", "Schlange", "Serpent", "Wąż", "Serpiente", "Serpente"],
              r"\w*snakes?\b|\w*pythons?\b|\w*boas?\b(?<!balboa)|\w*schlangen?\b|\w*natter(?:n|e|er)?\b|serpents?\b|couleuvres?|serpientes?|"
              r"serpent[ei]\b|\bwąż\w*|\bwęż\w*|\w*slang(?:en|e|er)?\b|pyton\w*|kígyó\w*|ヘビ|蛇|スネーク|パイソン|뱀|蟒"),
    "lizard": ("reptile", ["蜥蜴", "Lizard", "トカゲ", "Echse", "Lézard", "Jaszczurka", "Lagarto", "Lucertola"],
               r"lizards?\b|\w*geckos?\b|\w*gekko\w*|bearded\s+dragons?|iguanas?\b|\bskinks?\b|chameleons?|\w*agamen?\b|\w*agaam\b|\w*echsen?\b|"
               r"\w*leguane?n?\b|\w*chamäleons?|\w*waranen?\b|\w*waran\b|\w*varaan\b|\w*varanen\b|\btejus?\b|\btegus?\b|basilis[kc]e?n?\b|"
               r"lézards?|pogonas?\b|caméléons?|lagart[oa]s?\b|drag[oó]n(?:es)?\s+barbud\w*|camale[oó]n\w*|lucertol\w*|\bgec[oh]\w*|"
               r"jaszczur\w*|gekon\w*|\bagama\b|hagedis\w*|skægagam\w*|\bfirben\b|トカゲ|ヤモリ|フトアゴ|イグアナ|カメレオン|도마뱀|蜥蜴|守宮|鬃獅"),
    "amphibian": ("reptile", ["蛙等兩棲類", "Frog / amphibian", "カエル・両生類", "Frosch / Amphibie", "Grenouille / amphibien",
                              "Żaba / płaz", "Rana / anfibio", "Rana / anfibio"],
                  r"\bfrogs?\b|\btoads?\b|axolotls?|\bnewts?\b|salamand\w*|\w*fr[oö]sche?\b|\bkröten?\b|\w*molche?\b|grenouilles?|"
                  r"crapauds?|\branas?\b|\bsapos?\b|\brosp[oi]\b|\bżab[ay]\b|kikker\w*|カエル|ウーパールーパー|イモリ|개구리|蛙|蠑螈"),
    "fish": ("fish", ["魚", "Fish", "魚", "Fisch", "Poisson", "Ryba", "Pez", "Pesce"],
             r"\bfish(?:es)?\b|goldfish\w*|\bkois?\b|\bbettas?\b|\w*fische?\b|\w*welse?\b|poissons?\b|\bpeces\b|\bpez\b|\bpesc[ie]\b|"
             r"\bryb[ay]\w*|\w*vis(?:sen|je|jes)\b|goudvis\w*|\w*fisk\b|金魚|メダカ|魚|물고기"),
    "invertebrate": ("reptile", ["蜘蛛、蝸牛等", "Spider / snail etc.", "クモ・カタツムリなど", "Spinne / Schnecke usw.", "Araignée / escargot, etc.",
                                 "Pająk / ślimak itp.", "Araña / caracol, etc.", "Ragno / lumaca, ecc."],
                     r"tarantulas?|\w*spinnen?\b|scorpions?|\bsnails?\b|\w*schnecken?\b|hermit\s+crabs?|mygales?|araignées?|escargots?|"
                     r"\barañas?\b|\bragn[oi]\b|\bpająk\w*|\bślimak\w*|\w*slak(?:ken)?\b|\w*snegle?\b|タランチュラ|カタツムリ|ヤドカリ"),
    "donkey": ("horse", ["驢", "Donkey", "ロバ", "Esel", "Âne", "Osioł", "Burro", "Asino"],
               r"donkeys?\b|\bmules?\b|\w*esel\b|\bmaultiere?\b|\bânes?\b|\bânesses?\b|\bmulets?\b|\bburr[oa]s?\b|\basin[oi]\b|"
               r"\bosioł\w*|\bosł[ay]\w*|\bezels?\b|\bæs(?:el|ler)\w*|ロバ|당나귀|驢"),
    "horse": ("horse", ["馬", "Horse / pony", "馬・ポニー", "Pferd / Pony", "Cheval / poney", "Koń / kucyk", "Caballo / poni", "Cavallo / pony"],
              r"\bhorses?\b|\w*pon(?:y|ies|ys)\b|\bmares?\b|\bgeldings?\b|\bstallions?\b|\bfoals?\b|\bcobs?\b|thoroughbreds?|warmbloods?|"
              r"standardbreds?|\btrotters?\b|\bshetland\w*|\w*pferde?\b|\bstuten?\b|\bwallach\w*|\bhengste?\b|\bfohlen\b|\bcheva(?:l|ux)\b|"
              r"\bjuments?\b|\bponeys?\b|\bcaballos?\b|\byeguas?\b|\bponis?\b|\bcavall[oiae]\b|\bkoń\b|\bkonie?\b|\bklacz\w*|\bkucyk\w*|"
              r"\bpaard\w*|\bheste?n?\b|\bhästar?\b|ポニー|馬|말\b"),
    "alpaca": ("farm", ["羊駝", "Alpaca / llama", "アルパカ・ラマ", "Alpaka / Lama", "Alpaga / lama", "Alpaka / lama", "Alpaca / llama", "Alpaca / lama"],
               r"alpacas?\b|llamas?\b|alpak\w*|alpagas?\b|\blamas?\b|アルパカ|羊駝|草泥馬"),
    "goat": ("farm", ["山羊", "Goat", "ヤギ", "Ziege", "Chèvre", "Koza", "Cabra", "Capra"],
             r"\bgoats?\b|\w*ziegen?(?:b[öo]cke?|bock)?\b|chèvres?\b|\bcabras?\b|\bcapr[ae]\b|\bkoz[aąyę]\b|\bgeiten?\b|\bgeit(?:je|jes)?\b|"
             r"\w*geder?\b|\w*gedebukk?\w*|kecske\w*|ヤギ|山羊|염소"),
    "sheep": ("farm", ["綿羊", "Sheep", "ヒツジ", "Schaf", "Mouton", "Owca", "Oveja", "Pecora"],
              r"\bsheep\b|\blambs?\b|\bewes?\b|\w*schafe?\b|\bmoutons?\b|\bbrebis\b|\bovejas?\b|\bpecor[ae]\b|\bowc[aęy]\b|\bschaap\w*|"
              r"\bschapen\b|\bfår\b|ヒツジ|綿羊|绵羊"),
    "pig": ("farm", ["豬", "Pig", "ブタ", "Schwein", "Cochon", "Świnia", "Cerdo", "Maiale"],
            r"\bpigs?\b|pot[-\s]?bell\w*|\bhogs?\b|\bpiglets?\b|\w*schweine?\b|\bcochons?\b|\bcerd[oa]s?\b|\bmaial\w*|\bświni[aę]\w*|"
            r"\bświn(?:ka|ki|ek|kę)\b|\bvarkens?\b|\w*bugsvin\w*|\w*gris(?:en|e)?\b|ミニブタ|ブタ|豚|돼지|豬"),
    "cow": ("farm", ["牛", "Cow", "ウシ", "Rind", "Vache", "Krowa", "Vaca", "Mucca"],
            r"\bcows?\b|\bcattle\b|\bcalf\b|\bcalves\b|\bsteers?\b|\bkuh\b|\bkühe\b|\brinde?r?\b|\bkalb\b|\bvaches?\b|\bvacas?\b|"
            r"\bmucc\w*|\bkrow\w*|\bkoeien\b|ウシ|牛"),
    # words for a whole group: used only when nothing more exact is written
    "bird": ("bird", ["其他鳥類", "Bird", "鳥", "Vogel", "Oiseau", "Ptak", "Ave", "Uccello"],
             r"\bbirds?\b|\bfowls?\b|\bv[oö]gel\b|\boiseaux?\b|\baves?\b|\bpájaros?\b|\buccell\w*|\bptak\w*|\w*vogels?\b|\bfugle?\b|\bmadár\w*|"
             r"\bturkeys?\b|\bpeacocks?\b|\bpfau\w*|\bputen?\b|鳥"),
    "reptile": ("reptile", ["其他爬蟲", "Reptile", "爬虫類", "Reptil", "Reptile", "Gad", "Reptil", "Rettile"],
                r"reptil\w*|rettil[ei]\b|爬蟲|爬虫"),
    "small": ("small", ["其他小動物", "Small animal", "小動物", "Kleintier", "Petit animal", "Małe zwierzę", "Animal pequeño", "Piccolo animale"],
              r"\brodents?\b|small\s*(?:&|and)\s*furry|small\s+(?:mammal|animal)s?\b|kleintiere?\b|rongeurs?\b|roedor\w*|roditor\w*|"
              r"gryzo[ńn]\w*|knaagdier\w*|\bgnavere?\b"),
    "farm": ("farm", ["其他農場動物", "Farm animal", "家畜", "Nutztier", "Animal de ferme", "Zwierzę gospodarskie", "Animal de granja",
                      "Animale da fattoria"], r"farm\s+animals?\b|nutztiere?\b"),
    "other": ("", ["其他動物", "Other animal", "その他の動物", "Anderes Tier", "Autre animal", "Inne zwierzę", "Otro animal", "Altro animale"], ""),
}
GROUPS = {"small": "small", "bird": "bird", "reptile": "reptile", "fish": "fish", "horse": "horse", "farm": "farm"}  # group -> its general kind
GENERAL = ("bird", "reptile", "small", "farm", "other", "")  # kinds that only say the group, or nothing
# The kinds on the list: the ones that many people keep. Animals of every other kind are read but not listed; to show more,
# add the kind here.
LISTED = ("rabbit", "guinea_pig", "hamster", "parrot", "songbird", "turtle", "horse")
WORDS = {k: re.compile(v[2], re.I) for k, v in KINDS.items() if v[2]}
# breed names that mean a kind only when they stand where the breed is written ("Rex" is also a common name)
BREEDS = {
    "parrot": re.compile(r"\bsenegal\b|\bmeyer.?s\b|\bjardine.?s\b|poicephalus|\bpionus\b|ring\s?necks?\b|lineolated|\blinnies?\b|\bbourke.?s\b|"
                         r"alexandrine|red[-\s]bellied|\bderbyan\b|\bindian\s+ring", re.I),
    "rabbit": re.compile(r"\brex\b|holländer|\bangora\b|new\s+zealand|\bdutch\b|\bhotot\b|hermelin|californian|riesenscheck\w*|kleinscheck\w*|"
                         r"\bhimalayan\b|\bsatin\b|\bpolish\b|\bharlequin\b|\bbelgian\s+hare\b", re.I),
    "guinea_pig": re.compile(r"rosetten?\b|glatthaar|abyssinian|peru(?:vian|aner)|\bsheltie\b|\bcrested\b|\btexel\b|smooth\s+(?:hair|coat)|rough\s+coat|"
                             r"\bteddy\b", re.I),
}
# a card or page that says dog or cat, for the lists of all other animals
DOG_OR_CAT = re.compile(
    r"\b(?:dogs?|pupp(?:y|ies)|cats?|kittens?|domestic\s+(?:short|medium|long|semi)[\s-]*(?:long[\s-]*)?hair\w*|hunde?|hündin|welpen?|katzen?|kater|"
    r"hauskatze|europäisch\s+kurzhaar|chiens?|chiots?|chats?|chatons?|perr[oa]s?|cachorros?|gat[oa]s?|gatitos?|can[ei]|cuccioli|gatt[oi]|"
    r"psy|pies|kot(?:ka|y)?|kociak\w*|honden?|katten?|kat|hvalpe?|killinger?|labrador\w*|german\s+shepherd|schäferhund\w*|"
    r"(?:pit\s*bull|yorkshire|jack\s+russell|staffordshire)\w*|terriers?|chihuahuas?)\b|犬|猫|貓|狗|개\b|고양이", re.I)


def listed(rec):
    """Whether this animal's kind is on the list (an organisation, tier 3, has no kind)."""
    return rec.get("tier") == 3 or rec.get("kind") in LISTED


def names(kind):
    """{page language: name of the kind}"""
    return dict(zip(LANGS, KINDS[kind][1]))


def find(text, group=""):
    """The exact kind whose word comes first in the text ("" when there is none); group: only the kinds of that group."""
    best = None
    for i, (kind, rx) in enumerate(WORDS.items()):
        if kind in GENERAL or (group and KINDS[kind][0] != group):
            continue
        m = rx.search(text or "")
        if m and (best is None or (m.start(), i) < best[:2]):
            best = (m.start(), i, kind)
    return best[2] if best else ""


def group_in(text):
    """The group a text names in general words ("Pet Bird", "Kleintiere"), or ""."""
    hits = [(m.start(), g) for g in ("bird", "reptile", "small", "farm") for m in [WORDS[g].search(text or "")] if m]
    return min(hits)[1] if hits else ""


def breed_kind(breed, group=""):
    for kind, rx in BREEDS.items():
        if group in ("", KINDS[kind][0]) and rx.search(breed or ""):
            return kind
    return ""


def kind_of(texts, given="", breed=""):
    """The kind of an animal from the words about it, the most telling text first (breed, the card's short lines, the
    name, the whole card).

    given: what the list itself is about, a kind ("rabbit": every animal on the list is one), a group ("bird": the
    words may say which bird) or "" (a list of all other animals). Gives a group's general kind when only the group is
    known, and "" when nothing says the kind.
    """
    if given in KINDS and given not in GROUPS.values():
        return given
    group = given if given in GROUPS else ""
    k = find(breed, group) or breed_kind(breed, group)
    if k:
        return k
    said = ""  # the group named in general words
    for t in [breed] + list(texts):
        k = find(t, group)
        if k:
            return k
        g = "" if group else group_in(t)
        said = said or g
        if g in ("bird", "reptile"):  # "Pet Bird": the rest says which bird. "Kleintiere" and "Nutztiere" do not narrow
            group = g                 # the search: shelters also use them for birds and tortoises
    return GROUPS.get(group or said, "")


# the line of an animal's own page that names its kind or breed: "Especie Cabra", "Tierart: Deutsche Riesen", "Race Marsvin"
LABEL = re.compile(r"\b(?:Especie|Tierart|Species|Animal\s+type|Gatunek|Soort|Art|Rasse|Race|Rasa|Raza|Razza|Ras|Breed(?:\s+and\s+Colouring)?|Type)\b"
                   r"\s*:?\s+(?=(.{2,70}))|(?:種\s*類|品種|種別)\s*[:：]?\s*(?=(.{1,30}))")
FRAME = ["script", "style", "noscript", "nav", "header", "footer", "form", "aside", "select", "template", "title"]


def labelled(text, group=""):
    """(kind, the values) of the lines of a page that name the kind or breed ("Species Small&Furry ... Breed Hamster")."""
    values = []
    for m in LABEL.finditer(text):
        value = m.group(1) or m.group(2)
        cut = LABEL.search(value)  # the next label ends this one's value
        value = value[:cut.start()] if cut else value
        k = find(value[:40], group) or breed_kind(value[:25], group)
        if k:
            return k, values
        values.append(value[:25])
    return "", values


def from_page(html_text, name="", given=""):
    """(kind, says_dog_or_cat) from an animal's own page: the line that names the kind or breed, else the text about the
    animal, from its name on. Menus, forms and the rest of the site's frame are left out."""
    group = given if given in GROUPS else ""
    soup = BeautifulSoup(html_text, "lxml")
    about = [m.get("content") or "" for m in soup.find_all("meta") if (m.get("name") or m.get("property")) in ("description", "og:description")]
    for tag in soup(["script", "style", "noscript", "select", "form", "template", "title"]):
        tag.decompose()
    whole = " ".join(" ".join(x.split()) for x in soup.stripped_strings)
    for tag in soup(FRAME):
        tag.decompose()
    text = " ".join(" ".join(x.split()) for x in soup.stripped_strings)
    k, values = labelled(text, group)
    if not k and len(text) < 300:  # a page whose tags are not closed: what follows the menu counts as the menu
        text = whole
        k, values = labelled(text, group)
    if k:
        return k, False
    if DOG_OR_CAT.search(" ".join(values)):
        return "", True
    # else the text about the animal: the stretches that start with its name, in the order of the page
    starts = [m.start() for m in re.finditer(re.escape(name), text)] if name else []
    for a, b in zip(starts, starts[1:] + [len(text)]):
        k = find(text[a + len(name):min(b, a + 900)], group)
        if k:
            return k, False
    # else the first words of the page's own description
    k = next((find(x[:120], group) for x in about if find(x[:120], group)), "")
    return k, False


OPEN_MAX = 150  # animals' own pages opened per source and run


def settle(f, recs, before):
    """Learn the kind of the animals whose card does not say it: from yesterday's list (before: {id: record}), else from
    the animal's own page. An animal whose page says it is a dog or a cat is left out; one whose kind is not found is kept
    as its group ("bird") or as "other". Returns (records, number of pages opened)."""
    out, opened = [], 0
    for r in recs:
        k = r.get("kind") or ""
        if k in GENERAL and k != "farm" and r.get("tier") != 3 and r.get("list") != "help":  # no kind of the group "farm" is listed
            known = (before.get(r["id"]) or {}).get("kind") or ""
            if known not in GENERAL:
                k = known
            elif r.get("link") and r.get("link_kind") != "shelter" and opened < OPEN_MAX:
                opened += 1
                found, dog_or_cat = "", False
                try:
                    g = f.get(r["link"], timeout=40, retries=1)
                    if g.status_code == 200:
                        if "charset" not in (g.headers.get("content-type") or "").lower() and b"utf-8" in g.content[:3000].lower():
                            g.encoding = "utf-8"
                        found, dog_or_cat = from_page(g.text, r.get("name") or "", k if k in ("bird", "reptile") else "")
                except Exception as e:
                    print(f"  kind of {r['id']}: page not read: {type(e).__name__}", flush=True)
                if dog_or_cat and not found:
                    print(f"  left out, its page says dog or cat: {r['id']} {r['link']}", flush=True)
                    continue
                k = found or k
                if k in GENERAL:
                    print(f"  kind not found: {r['id']} {r.get('name')} {r['link']}", flush=True)
        r["kind"] = k or "other"
        out.append(r)
    return out, opened
