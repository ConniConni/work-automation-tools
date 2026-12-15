"""config.json に定義したパターンに従ってフォルダ構成を作成するツール（練習用の問題ファイル）。

このファイルは「問題用紙」です。各関数の中身を自分で実装してください。
進め方は make-dirs/EXERCISE.md、考え方は docs/SELF_STUDY_GUIDE.md を参照してください。

- 関数の名前・引数・戻り値の形（シグネチャ）は変えないでください。テストがこの形で呼び出します
- 各関数の docstring に「やること」「テストが期待すること」「ヒント」を書いています
- 実装したら `raise NotImplementedError` の行を消してください

使い方（完成後）:
    py make_dirs.py                                   # 対話形式
    py make_dirs.py "D:\\work\\ABC-001" -p 2 -y        # 引数指定・確認なし
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.json"

# TODO(フェーズ5): Windows でフォルダ名に使えない文字と予約名を、正規表現で定義する
#   ヒント: re.compile(r"...") で作る。r"..." は \ をそのまま書くための書き方
#   - 使えない文字: < > : " / \ | ? * と、制御文字（\x00〜\x1f）
#   - 予約名: CON PRN AUX NUL COM1〜COM9 LPT1〜LPT9（大文字・小文字は区別しない）。
#     "nul.txt" のように拡張子が付いていても予約名として扱う
#   調べるキーワード: Python re 文字クラス、re.IGNORECASE
# INVALID_CHARS = re.compile(...)
# RESERVED_NAMES = re.compile(...)


class ToolError(Exception):
    """利用者に表示するエラー（設定ミス・入力ミスなど）。

    利用者のミスを見つけたら、どの関数でも `raise ToolError("分かりやすいメッセージ")` で投げる。
    表示は main() がまとめて行う。（この部分は完成済み）
    """


@dataclass
class Pattern:
    """設定ファイルの 1 パターン分を入れる箱。（この部分は完成済み）"""

    name: str
    folders: list  # 要素は str または {"name": ..., "subfolders": [...]}
    subfolders: list[str]


@dataclass
class Config:
    """設定ファイル全体を入れる箱。（この部分は完成済み）"""

    default_parent: str
    patterns: list[Pattern]


# ---------------------------------------------------------------------------
# 設定ファイル（フェーズ3〜4）
# ---------------------------------------------------------------------------
def load_config(path: Path) -> Config:
    """設定ファイル（JSON）を読み、書き方が正しいか検証して Config を返す。

    やること:
        1. ファイルがなければ ToolError
        2. JSON として読む。壊れていれば ToolError
        3. patterns がリストで、1 つ以上あるか確認する
        4. 各パターンの name・folders・subfolders の型を確認し、Pattern を作る
        5. Config(default_parent=..., patterns=[...]) を返す

    テストが期待すること（-k "config or JSON" で確認）:
        - ファイルがない → ToolError。メッセージに「見つかりません」を含む
        - JSON が壊れている → ToolError。メッセージに「JSON 形式が不正」を含む
        - BOM 付き UTF-8 のファイルも読める
        - 型の間違い → ToolError。メッセージに「設定エラー」か「name」を含む
            * "subfolders": "成果物"（[ ] の付け忘れ）
            * "folders": "030.Research"（[ ] の付け忘れ）
            * folders の { } の中の subfolders が文字列
            * folders の { } に name がない
            * folders に数値などの文字列以外が入っている
            * パターンの name が文字列でない
        - defaultParent が書かれていなければ "" にする

    ヒント:
        - BOM 付きも読むには encoding="utf-8-sig"
        - json.JSONDecodeError を except で受け、ToolError に変えて投げ直す（raise ... from e）
        - 型の確認は isinstance(値, list) / isinstance(値, str)
        - 「文字列のリストか」の確認は何度も出てくるので、補助関数に分けると楽
        - なぜ型を確認するのか: ガイドのフェーズ4「入口で検証する」
    """
    raise NotImplementedError("TODO: load_config を実装する")


# ---------------------------------------------------------------------------
# 名前チェック・パス組み立て（フェーズ4〜5）
# ---------------------------------------------------------------------------
def check_folder_name(name: str) -> str | None:
    """フォルダ名が Windows で使えるか判定する。問題があれば理由（文字列）、なければ None を返す。

    テストが期待すること（-k "正しい名前 or 使えない名前" で確認）:
        - OK: "030.Research"、"成果物"、"050.Coding"、"a b"（途中の空白は OK）
        - NG: ""、"  "（空・空白だけ）、"a:b"、"a*b"、'a"b'、"a?b"（使えない文字）、
              "末尾ピリオド."、"末尾空白 "（末尾が空白かピリオド）、
              "CON"、"nul.txt"、"COM1"（予約名）

    ヒント:
        - ファイル上部の INVALID_CHARS / RESERVED_NAMES を先に定義する
        - 末尾の文字は name[-1] で取れる
        - なぜ末尾の空白がダメか: Windows が黙って削り、設定と違う名前になるため
    """
    raise NotImplementedError("TODO: check_folder_name を実装する")


def split_rel_path(rel: str, where: str) -> list[str]:
    """"成果物/レビュー" を ["成果物", "レビュー"] に分け、各階層の名前を検証して返す。

    引数:
        rel:   "/" または "\\" 区切りの相対パス
        where: エラーメッセージに入れる場所の説明（例: "パターン1 / 040.Design"）

    テストが期待すること:
        - 名前に問題があれば ToolError。メッセージに問題の名前そのもの（例: "030:Research"）を含む
        - 空になる場合（"" や "/" だけ）も ToolError

    ヒント:
        - re.split(r"[\\/]", rel) で "/" と "\\" の両方で分けられる
        - 分けた結果に空文字が混ざることがあるので取り除く
        - 各部分を check_folder_name で確認する
    """
    raise NotImplementedError("TODO: split_rel_path を実装する")


def build_targets(root: Path, pattern: Pattern) -> list[Path]:
    """作るフォルダのパスの一覧を、親 → 子の順で返す（root 自身を含む）。このツールの中心。

    重要: この関数ではフォルダを作らない。「何を作るか」を計算して返すだけ。
          （理由はガイドのフェーズ4「計算と副作用を分ける」）

    例: root = D:\\work\\ABC、folders = ["030.Research"]、subfolders = ["成果物"] のとき
        [D:\\work\\ABC, D:\\work\\ABC\\030.Research, D:\\work\\ABC\\030.Research\\成果物]

    folders の要素は 2 通り:
        - 文字列 "030.Research"            → その下に pattern.subfolders を作る
        - {"name": "040.Design", "subfolders": [...]}
                                            → その下に、この subfolders を作る
                                              （subfolders キーがなければ pattern.subfolders）
        - name や subfolders の要素は "成果物/レビュー記録" のように "/" で階層を書ける

    テストが期待すること（-k "構成 or サブフォルダ or 不正" で確認）:
        - 親が子より前に並ぶ
        - 同じパスが 2 回入らない（順序は保つ）
        - 名前に問題があれば ToolError（split_rel_path に任せればよい）

    ヒント:
        - Path は / でつなげる: root / "030.Research" / "成果物"
        - 順序を保って重複を除く定番: list(dict.fromkeys(リスト))
    """
    raise NotImplementedError("TODO: build_targets を実装する")


def resolve_root(raw: str, default_parent: str) -> Path:
    """入力されたトップフォルダの文字列を、Path にして返す。

    やること:
        - 前後の空白と '"' を取り除く（ドラッグ＆ドロップすると '"' が付くため）
        - 空なら ToolError
        - 相対パス（フォルダ名だけなど）なら、default_parent の下にする。
          default_parent が "" なら、今いるフォルダ（Path.cwd()）の下にする
        - 最後のフォルダ名を check_folder_name で確認し、問題があれば ToolError

    テストが期待すること（-k トップ で確認）:
        - '"C:\\...\\ABC"' のように '"' で囲まれていても正しく解釈する
        - resolve_root("ABC-001", "親フォルダ") → 親フォルダ / "ABC-001"
        - resolve_root("  ", "") → ToolError

    ヒント: Path.is_absolute()、Path.name
    """
    raise NotImplementedError("TODO: resolve_root を実装する")


def select_pattern(patterns: list[Pattern], key: str) -> Pattern:
    """番号（1 始まりの文字列）またはパターン名で、パターンを 1 つ選んで返す。

    テストが期待すること（-k 選べる で確認）:
        - "2" → patterns[1]（番号は 1 から数える）
        - パターン名そのもの → そのパターン
        - 範囲外の番号や存在しない名前 → ToolError

    ヒント: "2".isdigit()、int("2")
    """
    raise NotImplementedError("TODO: select_pattern を実装する")


# ---------------------------------------------------------------------------
# 表示・作成（フェーズ4）
# ---------------------------------------------------------------------------
def format_tree(root: Path, targets: list[Path]) -> list[str]:
    """確認画面に出すツリー表示を、1 行ずつの文字列のリストで返す。

    例（root 自身は表示しない。すでにあるフォルダには「（既存）」を付ける）:
          030.Research
              成果物
          040.Design（既存）

    このテストはないので、見た目は自由に決めてよい。

    ヒント: 深さは len(t.relative_to(root).parts) で分かる
    """
    raise NotImplementedError("TODO: format_tree を実装する")


def create_dirs(targets: list[Path]) -> tuple[int, int]:
    """フォルダを実際に作り、(作った数, すでにあったのでスキップした数) を返す。

    この関数だけがフォルダを作る（副作用がある）。

    テストが期待すること:
        - すでにあるフォルダはスキップし、中のファイルを消さない（何度実行しても安全）
        - 同じ名前の「ファイル」がある → ToolError。メッセージに「同名のファイル」を含む

    ヒント: Path.is_dir()、Path.exists()、Path.mkdir(parents=True)
    """
    raise NotImplementedError("TODO: create_dirs を実装する")


# ---------------------------------------------------------------------------
# メイン（フェーズ4）
# ---------------------------------------------------------------------------
def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """コマンドライン引数を解釈する。

    受け取るもの:
        root            位置引数。省略可（省略時は run() で入力を求める）
        -p / --pattern  パターン番号またはパターン名。省略可
        -c / --config   設定ファイルのパス。省略時は DEFAULT_CONFIG。型は Path
        -y / --yes      付けたら確認せずに作成する（True / False）

    ヒント: argparse.ArgumentParser、add_argument の nargs="?"、type=Path、action="store_true"
    """
    raise NotImplementedError("TODO: parse_args を実装する")


def run(args: argparse.Namespace) -> int:
    """全体の段取り役。各関数を順番に呼ぶ。終了コード（正常なら 0）を返す。

    流れ:
        1. load_config で設定を読む
        2. パターンが指定されていなければ、一覧を表示して input() で番号を聞く → select_pattern
        3. トップフォルダが指定されていなければ、input() で聞く → resolve_root
        4. build_targets で一覧を作り、format_tree で確認画面を表示する
        5. --yes でなければ input() で「作成しますか？ (y/N)」と聞き、y/yes 以外なら中止して 0 を返す
        6. create_dirs で作り、「完了: 作成 N 件 / 既存のためスキップ M 件」と表示する

    テストが期待すること（-k "main or 対話 or 2回 or 同名" で確認）:
        - input() は「パターン番号 → トップフォルダ → y/N」の順に呼ぶ（テストはこの順で答える）
        - 2 回目の実行では表示に「作成 0 件」を含む
        - n を選んだら何も作らない
    """
    raise NotImplementedError("TODO: run を実装する")


def main(argv: list[str] | None = None) -> int:
    """エラー処理の窓口。終了コードを返す。

    やること:
        - run(parse_args(argv)) を呼ぶ
        - ToolError を受け取ったら「エラー: メッセージ」を標準エラー出力（sys.stderr）に出し、1 を返す
        - Ctrl+C（KeyboardInterrupt）や入力の終わり（EOFError）も、中止として 1 を返す

    テストが期待すること:
        - main([フォルダ, "-p", "2", "-y", "-c", 設定]) でフォルダが作られ、0 が返る
        - 同名ファイルがあると 1 が返り、標準エラー出力に「同名のファイル」が出る

    ヒント:
        - print(..., file=sys.stderr)
        - 出力をファイルに流したときの文字化け対策（ガイドのフェーズ5）:
          sys.stdout.reconfigure(errors="replace")
        - なぜここでまとめて受け取るのか: ガイドのフェーズ4「エラーは投げる側と表示する側を分ける」
    """
    raise NotImplementedError("TODO: main を実装する")


if __name__ == "__main__":
    sys.exit(main())
