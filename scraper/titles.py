"""What the title of a Japanese rehoming post says about whether the animal is still offered.

On a posting board the owner often leaves the post standing and only changes its title: 里親様が決まりました, 譲渡完了,
ありがとうございました, 一旦受付中止します ... Such a post is not an offer any more (or not now). The wording is free, so the title is
first brought into one form (no spaces, signs or emoji between the letters: "決まりま し⭐️た" -> "決まりました"), then the
parts that say the opposite are taken out ("まだ決まっていません", "決まり次第終了", "キャンセルのため再募集"), and what is left is read.
"""
import re
import unicodedata

JAPANESE = re.compile(r"[぀-ヿ㐀-鿿]")
OPEN, CLOSE = "【", "】"  # all kinds of brackets become these; other signs become one "。"
BRACKETS = {**dict.fromkeys("【[(《<「『〈〔≪", OPEN), **dict.fromkeys("】])》>」』〉〕≫", CLOSE)}

WHO = r"(?:里親|飼い?主|譲渡|(?:御|ご)?家族|貰い手|もらい手|引き?取り?(?:手|先|者)|引き受け先|引取って?頂ける(?:人|方)|引き取って頂ける(?:人|方)|(?:御|ご)縁|行き?先|お?家|おうち|お迎え先)"
FOUND = r"(?:決ま(?:り|っ[たて])|決り|きま(?:り|っ[たて])|キマ(?:リ|ッ[タテ])|決定|見つか(?:り|っ[たて])|みつか(?:り|っ[たて]))"
ASKED = r"(?:応募|募集|問い?合わ?せ|連絡|コメント|メッセージ|申し?込み?|希望)"
PAUSE = r"(?:停止|中断|中止|休止|保留|ストップ|締め?切|〆切|締切|終了|止め(?:させ|ます)|止めさ|お休み|見合わせ|クローズ)"

# said about something that has not happened, or that was undone: taken out before the title is read
NOT_SO = re.compile("|".join((
    rf"(?:まだ|未だ)[^。{OPEN}{CLOSE}]{{0,14}}(?:決ま|きま|見つか|みつか)[^。{OPEN}{CLOSE}]{{0,8}}(?:せん|ない)",
    r"(?:決ま|きま|見つか|みつか)(?:ら(?:な|ず)|りませ|って(?:い|お)?(?:り)?ませ|って(?:い)?な[いか]|る(?:まで|よう|と|こと|の)|り(?:ますよう|ますまで)|れば|ったら|り次第)[^。]{0,8}(?:終了|締め?切\w?)?",
    r"(?:キャンセル|再募集|再投稿|再開|再掲|再度)[^。]{0,14}",
    r"(?:殺?処分|引っ?越し?|入院|入所|入居|転勤|帰国|手放すこと|苦渋の)[がにを]?決(?:定|ま[りっ])[^。]{0,4}|決定を",
    r"(?:ワクチン|接種|手術|去勢|避妊|不妊|トレーニング|トイレ|躾|しつけ|治療|投薬|登録|検査|駆除|繁殖|出産|授乳|離乳|ヒート|生理|期限|期間|子育て|現役|仕事)(?:が|は|も|全て|すべて|\d回)*(?:完了|終了|停止|中止|済み?)[^。【】]{0,3}",
    r"(?:閲覧|ご覧|見て|お?読み)[^。]{0,10}(?:ありがとう|有り?難う)[^。]{0,8}",
)))

CLOSED = re.compile("|".join((
    # a home was found
    rf"{WHO}[^。]{{0,9}}?{FOUND}", r"(?:見つか|みつか|決ま|きま)りま(?:し(?!たら)|$)", r"(?:里親|家族|方)[^。]{0,6}(?:あらわれ|現れ)まし", r"商談成立|成立しまし", rf"(?:新しい|素敵な|優しい|良い|とても良い|無事)[^。]{{0,10}}{FOUND}", r"お決まり|決まりそう|(?:既|すで)に決ま",
    rf"(?:^|[。{OPEN}])(?:無事)?(?:に)?(?:決定|決まりま|きまりま|決まった|見つかりま|完了|済み?(?:$|[。{CLOSE}]))", rf"決定(?:しました|致し|いたし|済|です|$|[。{CLOSE}])",
    r"(?:譲渡|譲り|引き?渡し|受け?渡し|お渡し|お?迎え|取引|手続き?)[^。]{0,8}(?:完了|終了|成立|済|決定|出来まし|できまし|終わり|になりました|(?:致|いた)?しました(?!ら))",
    r"(?:譲渡|引き?渡し|お?迎え)予定(?:者|に|$|[。】])|(?:譲渡|引き?渡し|お?迎え)日?(?:が)?決|\d{2,4}お迎え(?!可|でき|OK)|お迎え(?:があり|に来て(?:下さ|くださ)い)まし",
    r"譲渡(?:され(?:まし|た)|を?(?:中止|取り?やめ|とりやめ)|が(?:難し|でき(?:な|ま)|出来(?:な|ま))|(?:計画|調整|準備|手続き?|交渉)中)",
    r"(?:もとへ|元へ|元に|もとに|お?家へ|家族へ)[^。]{0,6}(?:行きまし|行くこと|旅立|巣立)|旅立ちまし|旅立って行|巣立ちまし|迎えられまし|迎えて(?:頂[きけ]|いただ[きけ]|もらい|貰い)まし|(?:貰われ|もらわれ)(?:まし|て(?:い|行)[きっ])|家族が(?:出来|でき)まし|幸せに(?:暮|くら)ら?して|卒業(?:しまし|です|決)",
    r"里親(?:さん|様|さま)?になって(?:下さ|くださ|くれ|頂|いただ)(?:っ|い|き)?(?:た(?!い|く)|まし)",
    # thanks to the people who asked: the poster has chosen or is choosing
    r"(?:ありがとう|有り?難う)(?:[ごこ][ざさ]?い|御座い)まし", r"^(?:ありがとう|有り?難う)(?:ございます|御座います)?。?$", r"(?:沢山|たくさん|多く|多数|大勢)[^。]{0,16}(?:ありがとう|有り?難う)",
    r"(?:御|ご)?縁[にを][^。]{0,4}(?:感謝|繋が|つなが|恵まれ)|(?:御|ご)縁が(?:あ|有)りました(?!ら)|(?:御|ご)縁を(?:頂|いただ)きまし|声が?[かけ]け?[^。]{0,4}感謝", rf"{ASKED}[^。]{{0,14}}(?:ありがとう|有り?難う|感謝)", r"皆(?:様|さん|さま)[^。]{0,6}(?:ありがとう|有り?難う)",
    # no more questions for now
    rf"(?:{ASKED}|受け?付け?|掲載|投稿|見学|一時|一旦|いったん|一度|1度|1次|1時|暫く|しばらく|とりあえず|多数|殺到)[^。]{{0,14}}{PAUSE}",
    rf"(?:^|[。{OPEN}]){PAUSE}(?:中|し|致|いた|です|$|[。{CLOSE}])", rf"(?<!の){PAUSE}(?:中(?!の)|(?:致|いた)?しま[すし]|させて|$|[{CLOSE}])", r"締め?切(?:ら|り(?:まし|$|[。】]))|締めさせ|〆切|(?:一旦|一時|一度)(?:募集)?(?:停|休|締)|募集停め|受け?付け?$",
    # somebody is being considered
    r"検討(?:中|いた|致|させ)|相談中|申請(?:中|あり)|申し?込み?(?:あり|済)|(?:^|[。】])お?申し?込み?中", r"(?:商談|交渉|選考|調整|お?話し?(?:合い)?|やり?取り|やりとり|面談|面会|取引|(?<!順次)対応)(?:中(?!の?心)|致し|いたし)", r"面会(?:が)?入りまし", r"お?話し?(?:を|が|は)[^。]{0,4}進|面(?:談|会)(?:あり|に進|が決|予定)|選考(?:中|致|いた|さ|に入)",
    r"トライ[アヤ]ル(?:中|決定|予定|開始|に(?:入|行)|へ)",
    rf"(?:方|人|県|府|都|道|様)から[^。]{{0,3}}希望(?:頂|いただ|あり|が)|希望者(?:様)?(?:多数|殺到)|{ASKED}(?:者|様)*が?(?:多数|殺到)(?:の|に)?(?:頂|いただ|つき|付き)|{ASKED}が?多く[^。]{{0,8}}(?:返|考え)",
    r"打ち?切", r"一旦募集(?:の方)?$|(?:為|ため)に?一$",
)))


def plain(title):
    """The title in one form: half width and full width alike, all brackets alike, no spaces or signs inside the words."""
    t = unicodedata.normalize("NFKC", title or "")
    out = []
    for ch in t:
        if ch in BRACKETS:
            out.append(BRACKETS[ch])
        elif ch in "。、,.!?:;/|…~〜":
            out.append("。" if ch in "。!?…" else "")
        elif ch == "ー" or ch.isalnum():
            out.append(ch)
    return re.sub(r"。+", "。", "".join(out))


def closed(title):
    """The words of a Japanese post's title that say the animal is taken, promised or not offered for now; "" when there are none."""
    if not title or not JAPANESE.search(title):
        return ""
    m = CLOSED.search(NOT_SO.sub("。", plain(title)))
    return m.group(0) if m else ""


# the board's part for dogs also holds posts about cats, birds, hamsters ... and announcements of adoption days
ANOTHER = re.compile(r"猫|ねこ|ネコ|ニャン|にゃん|キャット|うさぎ|ウサギ|兎|ハムスター|インコ|オウム|文鳥|小鳥|ニワトリ|(?:クサ|ミドリ|リク|ミシシッピ|アカミミ)?ガメ|亀|フェレット|モルモット|ハリネズミ|金魚|熱帯魚|メダカ|"
                     r"チンチラ|デグー|トカゲ|ヤモリ|ヘビ|ポニー|[🐱🐈🐰🐇🐹🐦🐢]")
OTHER_SENSE = re.compile(r"アゴはネコ|にゃんこの手|犬猫|(?:犬|人)に?(?:も|や|と)?猫|猫(?:ちゃん)?(?:とも|にも|と(?:の|仲|一緒|同居|暮)|も?(?:OK|ＯＫ|オッケー|可|大丈夫|好き|慣れ|平気))", re.I)
DOG_WORD = re.compile(r"犬|いぬ|イヌ|わんこ|ワンコ|わんちゃん|ワンちゃん|ワンチャン|チワワ|プードル|プー|ダックス|柴|コーギー|シーズ|ポメ|パグ|ブル|レトリ|ラブ|ゴールデン(?!ハム)|ハスキー|シュナ|マルチーズ|ヨーキ|ヨーク|ビーグル|ボーダー|テリア|"
                      r"スピッツ|ハウンド|シェパ|シェル|パピ|ペキ|キャバ|秋田|甲斐|紀州|土佐|スパニエル|ポインター|セッター|グレーハウンド|[🐶🐕🐩]")
DAY = re.compile(r"譲渡会")
ONE_DOG = re.compile(r"募集|参加|ちゃん|くん|クン|君|♂|♀|オス|メス|男の子|女の子|歳|才|ヶ月|か月|探して")


def not_one_dog(title):
    """True for a post in the dogs' part that is about another animal, or that only announces an adoption day."""
    t = unicodedata.normalize("NFKC", title or "")
    if ANOTHER.search(OTHER_SENSE.sub("", t)) and not DOG_WORD.search(t):
        return True
    return DAY.search(t) is not None and not ONE_DOG.search(t)
