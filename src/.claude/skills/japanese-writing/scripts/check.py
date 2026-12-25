#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = [
#     "sudachidict-core>=20261015",
#     "sudachipy>=0.7.0",
# ]
# ///
"""Flag mechanical notation issues in Japanese prose (Markdown or plain text).

Usage:
    check.py <file>...    check files
    check.py -            read the text from stdin

Rows are `line:col: rule: excerpt` under a `path:` line, followed by one fix
line per rule that fired. Exits 1 when any row is printed.
Fenced code blocks, inline code, and URLs are skipped.
"""

import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from sudachipy import Dictionary

if TYPE_CHECKING:
    from collections.abc import Iterator

    from sudachipy import Morpheme

JOYO = frozenset(
    Path(__file__).resolve().with_name("joyo.txt").read_text(encoding="utf-8").strip()
)
JA = r"ぁ-んァ-ヶー一-鿿𠀀-𯿿"
KANJI = re.compile(r"[一-鿿𠀀-𯿿]")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`]+`")
URL = re.compile(r"https?://\S+")
ISSUE_REF = re.compile(r"#\d+ (?=\S)")
SENTENCE_END = r"[。\uff01\uff1f」\uff09)]"
NUMERAL = r"[0-9\uff10-\uff19一二三四五六七八九十百千万]"
TOKENIZER = Dictionary().tokenizer()
PREDICATE = frozenset({"動詞", "形容詞", "助動詞"})
PHRASE_BOUNDARY = frozenset("、。\uff08\uff09「」")
HEADING = re.compile(r"^#{1,6}\s+")
LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
BLOCK_START = re.compile(r"^\s*(?:[-*+]\s|\d+[.)]\s|```|~~~|\||>)")
COLON_END = re.compile(r"[:\uff1a]\s*$")
CHAPTER_NUMBER = re.compile(r"\d{2}(?:\s|$)")
NOUN_PHRASE = frozenset({"名詞", "代名詞", "接頭辞", "接尾辞"})
FORMAL_NOUNS = frozenset({"とき", "時", "分", "ため", "ほう", "方", "こと", "もの"})
LIGHT_VERBS = frozenset({"する", "ある", "いる", "なる", "できる", "出来る"})
MIN_REPEATS = 3
MIN_INTRO_LENGTH = 3
SENTENCE_BREAK = re.compile(r"[。\uff01\uff1f|]")


class Word(NamedTuple):
    lemmas: frozenset[str]
    example: str
    followed_by: str | None = None
    skip_after: re.Pattern[str] | None = None
    skip_preceded_by: re.Pattern[str] | None = None


class WordRule(NamedTuple):
    hint: str
    row: str
    words: tuple[Word, ...]


HINTS = {
    "ending": "文末を「だ」「である」で結ばず、述語を動詞に言い換える"
    " (原因は設定だ -> 原因は設定にある、確認が必要だ -> 確認が要る)",
    "superlative": "「最も〜の一つ」をやめ、比べた対象と結果を書くか削る"
    " (Don't Overstateの表「最上級や比較、大げさな言い方」の型)",
    "wordy": "短い形に直す"
    " (利用することができる -> 利用できる、調査を実施した -> 調査した、"
    "約20名くらい -> 約20名、問題があるということになる -> 問題がある、"
    "違和感を感じる -> 違和感がある)",
    "weight": "重みだけを示す「重要」を、判断の基準か、"
    "何が何にどう影響するかを書いた文に直す"
    " (重要なのは、Xを守ることです -> 〜を選ぶ基準は、Xを守れるかです)。"
    "書けなければ文ごと削る",
    "intro": "リストやコードの前の、述語とコロンで終わる導入文を、"
    "項目が何かを言う文にして句点で終えるか、導入文ごと削る。"
    "「主な」のような範囲を限る語は、削らずに残す"
    " (主な理由は以下の通りです\uff1a -> 遅い主な原因は次の処理です。、"
    "実行します: -> 次のコマンドで起動する。)",
    "spacing": "スペースを詰める (APIで取得、3件)。"
    "既存の文書を直すときも詰める。既存の文書へ文を書き足すときに限り、"
    "その文書がスペースを空けて書いていれば、書き足す文もそれに合わせる",
    "bold-label": "太字とラベルを外し、ラベルの意味を説明の文に入れる"
    " (- **応答の遅さ**: ピーク時は3秒かかる -> ピーク時は応答に3秒かかる)",
    "dash": "文を分け、文どうしの関係を接続詞か語順で示す",
    "genitive": "「の」が3回以上続く名詞句を、意味を変えずに言い換える"
    " (画面の上部のボタンの色 -> 画面上部にあるボタンの色)。"
    "言い換えに原文にない語が要るときは直さない",
    "verb-repeat": "1文に3回以上出る同じ動詞を、文を分けるか重なった動詞を削って減らす"
    " (変えるたびに、変えた値を変えた順に記録する -> "
    "変えるたびに、値を変更順に記録する)",
    "heading": "見出しを名詞句にし、読点と章の番号を外す"
    " (テストのない処理と、〜が見つかった -> PRのCIで見つかったテストの抜け、"
    "01 -> 外す)。"
    "既存の文書の見出しは変えず、直す案を指摘する",
    "comma": "述語を含まない「〜を」「〜が」の直後の読点を消す"
    " (分岐を、どのテストも -> 分岐をどのテストも)",
    "abbrev": "略さずに書く (repo -> リポジトリ)",
    "non-joyo": "仮名で書く (揃える -> そろえる)。固有名詞と引用した原文の語は変えない",
}
RULES = [
    ("ending", re.compile(rf"(である|(?<![まな])だ)(?={SENTENCE_END}|\s*$)")),
    ("superlative", re.compile(r"最も[^。、]{1,15}?の(?:一つ|ひとつ|1つ)")),
    ("wordy", re.compile(r"(?<=[うくぐすつぬぶむる])ことができ|を実施[しすさ]")),
    ("wordy", re.compile(rf"約{NUMERAL}+\S{{0,4}}?(くらい|ぐらい|ほど|程度)")),
    ("wordy", re.compile(r"ということにな|違和感を感じ")),
    (
        "weight",
        re.compile(rf"重要なのは|が重要(?:である|です|だ)(?={SENTENCE_END}|\s*$)"),
    ),
    (
        "spacing",
        re.compile(rf"(?<=[A-Za-z0-9]) (?=[{JA}])|(?<=[{JA}]) (?=[A-Za-z0-9])"),
    ),
    ("bold-label", re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\*\*[^*]+\*\*\s*[:\uff1a]")),
    ("dash", re.compile(r"[\u2014\u2015]")),
    ("abbrev", re.compile(r"(?<![A-Za-z])[Rr]epos?(?![A-Za-z])")),
]
WORD_RULES: dict[str, WordRule] = {
    "kanji-noun": WordRule(
        hint="英語の用語に当てた1字の名詞を、その分野の呼び名か数値に直す",
        row="英語の用語を漢字に直訳する",
        words=(
            Word(frozenset({"床"}), "床 (floor) -> 下限"),
            Word(
                frozenset({"軸"}),
                "評価軸 -> 評価の基準",
                skip_after=re.compile(r"[A-Za-z]"),
            ),
            Word(
                frozenset({"面"}),
                "API面 -> API",
                skip_after=re.compile(r"規約"),
            ),
            Word(
                frozenset({"版"}),
                "v2版 -> v2、macOS版 -> macOS向け",
                skip_after=re.compile(r"修正|最新|正式|[αβ]|アルファ|ベータ|.*語"),
            ),
        ),
    ),
    "calque-noun": WordRule(
        hint="分野に定着した呼び名がある概念を日常語で呼んだ名詞を、その呼び名に直す",
        row="分野に定着した言葉がある概念を、日常語で言い換える",
        words=(
            Word(frozenset({"道具"}), "道具 -> ツール"),
            Word(frozenset({"仕事"}), "仕事 -> 処理"),
            Word(
                frozenset({"部品", "部品化"}),
                "部品 -> 要素、部品化する -> コンポーネントに分ける",
            ),
            Word(frozenset({"正本"}), "正本 -> 〜を正とする"),
            Word(
                frozenset({"組み立て"}),
                "組み立て式のAPI -> Composable API",
                followed_by="式",
            ),
            Word(frozenset({"配線"}), "配線する -> 接続する"),
            Word(
                frozenset({"時計"}),
                "サーバーの時計 -> サーバーの現在時刻",
            ),
            Word(frozenset({"知らせ"}), "エラーの知らせ -> エラーの通知"),
        ),
    ),
    "metaphor": WordRule(
        hint="比喩の動詞や副詞を、何がどうなるかを表す語に直す",
        row="比喩をそのまま使う",
        words=(
            Word(
                frozenset({"届く", "届ける"}),
                "読者に届く -> 読者に伝わる、通知が届く -> 通知が来る",
                skip_preceded_by=re.compile(
                    r"(?:数値|値|目標|水準|基準|[0-9\uff10-\uff19]+(?:\.[0-9]+)?[%\uff05]?)に[はも]?$"
                ),
            ),
            Word(
                frozenset({"受ける"}),
                "引数で値を受ける -> 引数で値を受け取る、"
                "負の値を受けない -> 負の値は使えない",
                skip_preceded_by=re.compile(
                    r"(?:^|[^_A-Za-z0-9])(?:から|[をではもがに])$|[^をではもがにら]$"
                ),
            ),
            Word(
                frozenset({"拾う", "拾える"}),
                "対象を拾う -> 対象を選ぶ、変更を拾えない -> 変更を検知できない",
            ),
            Word(frozenset({"効く"}), "設定が効く -> 設定が適用される"),
            Word(frozenset({"静か"}), "静かに失敗する -> 気づかないうちに失敗する"),
            Word(frozenset({"壊れる"}), "ビルドが壊れる -> ビルドが失敗する"),
            Word(frozenset({"黙る"}), "黙って上書きする -> 知らせずに上書きする"),
            Word(frozenset({"まるで"}), "まるで止まったように遅い -> 遅い"),
        ),
    ),
}


def lines_to_check(text: str) -> Iterator[tuple[int, str, str]]:
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        masked = line
        for pattern, fill in ((URL, "x"), (INLINE_CODE, "_"), (ISSUE_REF, "#")):
            masked = pattern.sub(lambda m, f=fill: f * len(m.group()), masked)
        yield number, line, masked


def heading_findings(masked: str) -> Iterator[int]:
    marker = HEADING.match(masked)
    if not marker:
        return
    title = masked[marker.end() :].rstrip()
    content = [
        m for m in TOKENIZER.tokenize(title) if m.part_of_speech()[0] != "補助記号"
    ]
    if (
        CHAPTER_NUMBER.match(title)
        or "、" in title
        or (content and content[-1].part_of_speech()[0] in PREDICATE)
    ):
        yield 0


def comma_findings(masked: str) -> Iterator[int]:
    phrase: list[Morpheme] = []
    for morpheme in TOKENIZER.tokenize(masked):
        surface = morpheme.surface()
        if surface == "、" and len(phrase) > 1:
            last = phrase[-1].part_of_speech()
            if (
                last[1] == "格助詞"
                and phrase[-1].surface() in {"を", "が"}
                and all(m.part_of_speech()[0] not in PREDICATE for m in phrase)
            ):
                yield phrase[0].begin()
        if surface in PHRASE_BOUNDARY or surface.isspace():
            phrase = []
        else:
            phrase.append(morpheme)


def genitive_findings(masked: str) -> Iterator[int]:
    start: int | None = None
    count = 0
    previous = ""
    for morpheme in TOKENIZER.tokenize(masked):
        pos = morpheme.part_of_speech()
        if pos[1] == "格助詞" and morpheme.surface() == "の":
            if previous not in FORMAL_NOUNS:
                count += 1
                if count == MIN_REPEATS and start is not None:
                    yield start
        elif pos[0] in NOUN_PHRASE or pos == ("補助記号", "一般", "*", "*", "*", "*"):
            if start is None:
                start = morpheme.begin()
        else:
            start, count = None, 0
        previous = morpheme.surface()


def verb_repeat_findings(masked: str) -> Iterator[int]:
    offset = 0
    for sentence in SENTENCE_BREAK.split(masked):
        first: dict[str, int] = {}
        seen: dict[str, int] = {}
        previous = ""
        for morpheme in TOKENIZER.tokenize(sentence):
            lemma = morpheme.dictionary_form()
            if (
                morpheme.part_of_speech()[0] == "動詞"
                and lemma not in LIGHT_VERBS
                and previous not in {"て", "で"}
            ):
                first.setdefault(lemma, offset + morpheme.begin())
                seen[lemma] = seen.get(lemma, 0) + 1
                if seen[lemma] == MIN_REPEATS:
                    yield first[lemma]
            previous = morpheme.surface()
        offset += len(sentence) + 1


def colon_findings(text: str) -> Iterator[tuple[int, int]]:
    lines = text.splitlines()
    for number, _, masked in lines_to_check(text):
        colon = COLON_END.search(masked)
        if HEADING.match(masked) or not colon:
            continue
        lead = LIST_MARKER.sub("", masked[: colon.start()]).strip()
        following = next((line for line in lines[number:] if line.strip()), "")
        if (
            len(lead) < MIN_INTRO_LENGTH
            or not re.search(rf"[{JA}]$", lead)
            or not BLOCK_START.match(following)
        ):
            continue
        content = [
            m for m in TOKENIZER.tokenize(lead) if m.part_of_speech()[0] != "補助記号"
        ]
        if content and content[-1].part_of_speech()[0] not in {"名詞", "接尾辞"}:
            yield number, colon.start()


def word_findings(masked: str) -> Iterator[tuple[int, str, str]]:
    morphemes = list(TOKENIZER.tokenize(masked))
    surfaces = ["", *(m.surface() for m in morphemes)]
    lemmas = [*(m.dictionary_form() for m in morphemes), ""]
    for index, morpheme in enumerate(morphemes):
        previous, lemma, following = surfaces[index], lemmas[index], lemmas[index + 1]
        for rule, word_rule in WORD_RULES.items():
            for word in word_rule.words:
                if (
                    lemma in word.lemmas
                    and word.followed_by in {None, following}
                    and not (word.skip_after and word.skip_after.fullmatch(previous))
                    and not (
                        word.skip_preceded_by
                        and word.skip_preceded_by.search(masked[: morpheme.begin()])
                    )
                ):
                    yield morpheme.begin(), rule, word.example


def findings(text: str) -> list[tuple[int, int, str, str]]:
    found: list[tuple[int, int, str, str]] = []
    for number, _, masked in lines_to_check(text):
        found += [
            (number, m.start(), rule, "")
            for rule, pattern in RULES
            for m in pattern.finditer(masked)
        ]
        found += [
            (number, col, rule, example) for col, rule, example in word_findings(masked)
        ]
        found += [(number, col, "heading", "") for col in heading_findings(masked)]
        found += [(number, col, "comma", "") for col in comma_findings(masked)]
        found += [(number, col, "genitive", "") for col in genitive_findings(masked)]
        found += [
            (number, col, "verb-repeat", "") for col in verb_repeat_findings(masked)
        ]
        found += [
            (number, m.start(), "non-joyo", "")
            for m in KANJI.finditer(masked)
            if m.group() not in JOYO
        ]
    found += [(number, col, "intro", "") for number, col in colon_findings(text)]
    return sorted(found)


def check(path: str, text: str) -> dict[str, list[str]]:
    lines = text.splitlines()
    fired: dict[str, list[str]] = {}
    rows = findings(text)
    if rows:
        print(f"{path}:")
    for number, col, rule, example in rows:
        line = lines[number - 1]
        excerpt = line[max(col - 10, 0) : col + 10].strip()
        print(f"{number}:{col + 1}: {rule}: {excerpt}")
        examples = fired.setdefault(rule, [])
        if example and example not in examples:
            examples.append(example)
    return fired


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    fired: dict[str, list[str]] = {}
    for arg in args:
        text = sys.stdin.read() if arg == "-" else Path(arg).read_text(encoding="utf-8")
        for rule, examples in check("<stdin>" if arg == "-" else arg, text).items():
            merged = fired.setdefault(rule, [])
            merged += [e for e in examples if e not in merged]
    for rule, hint in HINTS.items():
        if rule in fired:
            print(f"fix {rule}: {hint}")
    for rule, word_rule in WORD_RULES.items():
        if rule in fired:
            print(
                f"fix {rule}: {word_rule.hint}"
                f" (Use the Reader's Wordsの表「{word_rule.row}」の型)。"
                f"例: {'、'.join(fired[rule])}"
            )
    sys.exit(1 if fired else 0)


if __name__ == "__main__":
    main()
