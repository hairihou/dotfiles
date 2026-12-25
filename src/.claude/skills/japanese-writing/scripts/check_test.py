#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = [
#     "sudachidict-core>=20261015",
#     "sudachipy>=0.7.0",
# ]
# ///
"""Check the word rules in check.py against their cases and SKILL.md.

Usage:
    check_test.py

Prints each case whose result differs from the expectation and exits 1 when
any differs.
"""

import runpy
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent
CHECK = runpy.run_path(str(SCRIPTS / "check.py"))
SKILL = (SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8")

CASES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "superlative": (
        (
            "少子高齢化は、日本社会が直面する最も深刻な課題の一つである。",
            "最も使われている形式のひとつです。",
        ),
        ("最も遅い処理を1つ選ぶ。", "最もよい方法は、一つずつ直すことです。"),
    ),
    "wordy": (
        (
            "利用することができる。",
            "調査を実施した。",
            "約20名くらい。",
            "問題があるということになる。",
            "違和感を感じる。",
        ),
        ("利用できる。", "違和感がある。", "ということで、変更する。"),
    ),
    "weight": (
        (
            "重要なのは、Xを守ることです。",
            "環境整備が重要である。",
            "テストを足すことが重要です。",
        ),
        (
            "重要度を決める。",
            "重要な変更は次のファイルにある。",
            "重要な課題に挙げる。",
        ),
    ),
    "intro": (
        (
            "主な理由は以下の通りです\uff1a\n\n- 速い",
            "実行します:\n```sh\nls\n```",
            "例えば:\n- A",
            "- 対象は次の2つを確認します\uff1a\n  - A",
        ),
        (
            "使用方法:\n- A",
            "例:\n- A",
            "Usage:\n- A",
            "設定します:\n\n本文が続く。",
            "## 実行します:\n- A",
            "成果物は次のとおり。\n- A",
            "`syncify()`:\n- A",
        ),
    ),
    "genitive": (
        (
            "画面の上部のボタンの色を変える。",
            "このページの表の列の幅をそろえる。",
            "`foo`の設定の値の型を見る。",
        ),
        (
            "literalの型のrefを渡す。",
            "設定のときの画面の色。",
            "画面の色に含まれる値の項目の名前。",
            "使うのは画面の色の値です。",
        ),
    ),
    "verb-repeat": (
        (
            "選ぶたびに一覧は閉じず、選んだ項目を選んだ順に並べる。",
            "変えるたびに、変えた値を変えた順に記録する。",
        ),
        (
            "選ぶたびに一覧は閉じない。選んだ項目を選んだ順に並べる。",
            "表示して、表示した値を確かめてから表示する画面を決める。",
            "設定し、確認し、反映する。",
            "見てみる、置いておく、見る。",
        ),
    ),
    "kanji-noun": (
        (
            "コントラスト比の床を決める。",
            "評価軸をそろえる。",
            "API面を整理する。",
            "v2版を出す。",
            "macOS版を配る。",
        ),
        (
            "X軸と縦軸と横軸を描く。",
            "車軸と地軸と枢軸。",
            "一面、仮面、画面、海面、顔面、局面、曲面、工面、字面。",
            "書面、図面、水面、正面、赤面、前面、全面、帳面、直面。",
            "地面、断面、対面、当面、盤面、反面、背面、表面、譜面。",
            "文面、平面、方面、覆面、真面目、紙面、誌面、額面、路面、洗面、場面。",
            "面会、面積、面接、面談、面倒、面白い、面目。",
            "修正版と最新版と日本語版。",
            "α版とβ版、アルファ版とベータ版、正式版。",
            "規約面で確認する。",
            "側面、両面印刷、多面的、面する。",
            "初版と新版。",
        ),
    ),
    "calque-noun": (
        (
            "道具をそろえる。",
            "仕事を並べる。",
            "部品を組む。",
            "画面を部品化する。",
            "正本を決める。",
            "組み立て式のAPIにする。",
            "APIを配線する。",
            "DBの時計を使う。",
            "手元の時計で測る。",
            "エラーの知らせを出す。",
        ),
        (
            "腕時計を着ける。",
            "時計回りに回す。",
            "掛け時計と道具箱と仕事量。",
            "家具の組み立てを頼む。",
            "お知らせを読む。",
            "変更を知らせる。",
        ),
    ),
    "metaphor": (
        (
            "読者に届く文にする。",
            "通知が届く。",
            "値は`v-model`で受ける。",
            "`class`を受けない。",
            "focusを受ける要素。",
            "既定値を`config`から受けます。",
            "対象を拾う。",
            "変更を拾えない。",
            "設定が効く。",
            "静かに失敗する。",
            "ビルドが壊れる。",
            "黙って上書きする。",
            "まるで止まったように遅い。",
            "通知を届ける。",
            "設定が効かない。",
        ),
        (
            "届出と届け出を出す。",
            "効果と効率を測る。",
            "届け先と効き目。",
            "提供元の数値に届かない。",
            "3.8%には届かない。",
            "目標に届いた。",
            "レビューを受ける。",
            "顧客から相談を受けた。",
            "値を`v-model`で受け取る。",
            "申請を受け付ける。",
        ),
    ),
}


def main() -> None:
    failed = False
    for rule, word_rule in CHECK["WORD_RULES"].items():
        if word_rule.row not in SKILL:
            print(f"{rule}: row not in SKILL.md: {word_rule.row}")
            failed = True
        flagged = CASES.get(rule, ((), ()))[0]
        examples = {
            example for text in flagged for *_, example in CHECK["findings"](text)
        }
        for word in word_rule.words:
            if word.example not in examples:
                print(f"{rule}: no flagged case: {word.example}")
                failed = True
    for rule, (flagged, passed) in CASES.items():
        for text, expected in [(t, True) for t in flagged] + [
            (t, False) for t in passed
        ]:
            fired = any(found == rule for _, _, found, _ in CHECK["findings"](text))
            if fired != expected:
                verb = "missed" if expected else "flagged"
                print(f"{rule}: {verb}: {text}")
                failed = True
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
