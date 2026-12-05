"""config.json に定義したパターンに従ってフォルダ構成を作成するツール。

使い方:
    py make_dirs.py                                   # 対話形式
    py make_dirs.py "D:\\案件\\ABC-001" -p 2 -y        # 引数指定・確認なし
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.json"

# Windows でフォルダ名に使えない文字（制御文字を含む）と予約名
INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED_NAMES = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?$", re.IGNORECASE)


class ToolError(Exception):
    """利用者に表示するエラー（設定ミス・入力ミスなど）。"""


@dataclass
class Pattern:
    name: str
    folders: list  # 要素は str または {"name": ..., "subfolders": [...]}
    subfolders: list[str]


@dataclass
class Config:
    default_parent: str
    patterns: list[Pattern]


# ---------------------------------------------------------------------------
# 設定ファイル
# ---------------------------------------------------------------------------
def load_config(path: Path) -> Config:
    if not path.is_file():
        raise ToolError(f"設定ファイルが見つかりません: {path}")
    try:
        # utf-8-sig: メモ帳で「UTF-8 (BOM 付き)」保存された場合も読めるようにする
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise ToolError(f"設定ファイルの JSON 形式が不正です: {path}\n  {e.lineno} 行目 {e.colno} 文字目: {e.msg}") from e

    if not isinstance(data, dict):
        raise ToolError("設定ファイルは { ... } の形で書いてください")
    raw_patterns = data.get("patterns")
    if not isinstance(raw_patterns, list) or not raw_patterns:
        raise ToolError("設定ファイルに patterns が [ ... ] の形で定義されていません")
    default_parent = data.get("defaultParent") or ""
    if not isinstance(default_parent, str):
        raise ToolError("defaultParent は文字列で書いてください")

    patterns = []
    for i, p in enumerate(raw_patterns, start=1):
        if not isinstance(p, dict) or not isinstance(p.get("name"), str) or not p["name"]:
            raise ToolError(f"{i} 番目のパターンに name（文字列）がありません")
        where = p["name"]
        folders = _string_list(p.get("folders", []), f"{where} の folders", allow_dict=True)
        for entry in folders:
            if isinstance(entry, dict):
                if not isinstance(entry.get("name"), str):
                    raise ToolError(f"設定エラー（{where}）: folders の {{ }} には name（文字列）が必要です: {entry!r}")
                if "subfolders" in entry:
                    _string_list(entry["subfolders"], f"{where} / {entry['name']} の subfolders")
        patterns.append(
            Pattern(
                name=p["name"],
                folders=folders,
                subfolders=_string_list(p.get("subfolders", []), f"{where} の subfolders"),
            )
        )
    return Config(default_parent=default_parent, patterns=patterns)


def _string_list(value, where: str, allow_dict: bool = False) -> list:
    """value が文字列のリストであることを確認する。

    "subfolders": "成果物" のように [ ] を付け忘れると、Python では 1 文字ずつ
    分解されて「成」「果」「物」フォルダができてしまうため、ここで止める。
    """
    if not isinstance(value, list):
        raise ToolError(f"設定エラー: {where} は [ ... ] のリストで書いてください（例: [\"成果物\"]）")
    allowed = (str, dict) if allow_dict else (str,)
    for item in value:
        if not isinstance(item, allowed):
            raise ToolError(f"設定エラー: {where} に文字列以外の値があります: {item!r}")
    return list(value)


# ---------------------------------------------------------------------------
# 名前チェック・パス組み立て
# ---------------------------------------------------------------------------
def check_folder_name(name: str) -> str | None:
    """問題があれば理由を返す。問題なければ None。"""
    if not name or not name.strip():
        return "空の名前です"
    if INVALID_CHARS.search(name):
        return '使用できない文字 (< > : " / \\ | ? *) が含まれています'
    if name[-1] in " .":
        return "末尾が空白またはピリオドです"
    if RESERVED_NAMES.match(name):
        return "Windows の予約名です"
    return None


def split_rel_path(rel: str, where: str) -> list[str]:
    """'成果物/レビュー' を ['成果物', 'レビュー'] に分け、各階層の名前を検証する。"""
    parts = [p for p in re.split(r"[\\/]", rel) if p != ""]
    if not parts:
        raise ToolError(f"設定エラー（{where}）: 空のフォルダ名があります")
    for part in parts:
        reason = check_folder_name(part)
        if reason:
            raise ToolError(f"設定エラー（{where}）: '{part}' は{reason}")
    return parts


def build_targets(root: Path, pattern: Pattern) -> list[Path]:
    """作成するフォルダの一覧を、親→子の順で返す（root 自身を含む）。"""
    targets: list[Path] = [root]
    for entry in pattern.folders:
        if isinstance(entry, str):
            name, subs = entry, pattern.subfolders
        elif isinstance(entry, dict) and "name" in entry:
            # このフォルダだけサブフォルダを変える場合
            name = entry["name"]
            subs = entry["subfolders"] if "subfolders" in entry else pattern.subfolders
        else:
            raise ToolError(f"設定エラー（{pattern.name}）: folders の書き方が不正です: {entry!r}")

        where = f"{pattern.name} / {name}"
        folder = root
        for part in split_rel_path(name, where):
            folder = folder / part
            targets.append(folder)
        for sub in subs:
            sub_path = folder
            for part in split_rel_path(sub, where):
                sub_path = sub_path / part
                targets.append(sub_path)

    # 重複を除く（順序は維持）
    return list(dict.fromkeys(targets))


def resolve_root(raw: str, default_parent: str) -> Path:
    text = raw.strip().strip('"').strip()
    if not text:
        raise ToolError("トップフォルダが入力されていません")
    path = Path(text)
    if not path.is_absolute():
        base = Path(default_parent) if default_parent else Path.cwd()
        path = base / path
    reason = check_folder_name(path.name)
    if reason:
        raise ToolError(f"トップフォルダ名 '{path.name}' は{reason}")
    return path


def select_pattern(patterns: list[Pattern], key: str) -> Pattern:
    """番号（1 始まり）またはパターン名で選ぶ。"""
    key = key.strip()
    if key.isdigit() and 1 <= int(key) <= len(patterns):
        return patterns[int(key) - 1]
    for p in patterns:
        if p.name == key:
            return p
    raise ToolError(f"パターン '{key}' が見つかりません")


# ---------------------------------------------------------------------------
# 表示・作成
# ---------------------------------------------------------------------------
def format_tree(root: Path, targets: list[Path]) -> list[str]:
    lines = []
    for t in targets:
        if t == root:
            continue
        depth = len(t.relative_to(root).parts)
        mark = "（既存）" if t.exists() else ""
        lines.append("  " + "    " * (depth - 1) + t.name + mark)
    return lines


def create_dirs(targets: list[Path]) -> tuple[int, int]:
    """フォルダを作成し、(作成数, 既存でスキップした数) を返す。"""
    created = skipped = 0
    for t in targets:
        if t.is_dir():
            skipped += 1
        elif t.exists():
            raise ToolError(f"同名のファイルが存在するためフォルダを作れません: {t}")
        else:
            t.mkdir(parents=True)
            created += 1
    return created, skipped


# ---------------------------------------------------------------------------
# メイン
# ---------------------------------------------------------------------------
def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="設定ファイルのパターンに従ってフォルダ構成を作成します。")
    parser.add_argument("root", nargs="?", help="トップフォルダのパス（省略時は入力を求める）")
    parser.add_argument("-p", "--pattern", help="パターン番号またはパターン名（省略時はメニューから選ぶ）")
    parser.add_argument("-c", "--config", type=Path, default=DEFAULT_CONFIG, help="設定ファイルのパス")
    parser.add_argument("-y", "--yes", action="store_true", help="確認せずに作成する")
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    config = load_config(args.config)

    pattern_key = args.pattern
    if not pattern_key:
        print("\n作成するパターンを選んでください:")
        for i, p in enumerate(config.patterns, start=1):
            print(f"  [{i}] {p.name}")
        pattern_key = input("番号: ")
    pattern = select_pattern(config.patterns, pattern_key)

    raw_root = args.root
    if not raw_root:
        print("\nトップフォルダのパスを入力してください（エクスプローラーからドラッグ＆ドロップ可）")
        if config.default_parent:
            print(f"  ※フォルダ名だけ入力した場合は {config.default_parent} の下に作成します")
        raw_root = input("トップフォルダ: ")
    root = resolve_root(raw_root, config.default_parent)

    targets = build_targets(root, pattern)

    print(f"\nパターン : {pattern.name}")
    print(f"作成先   : {root}")
    print("\n".join(format_tree(root, targets)))
    print()

    if not args.yes:
        answer = input("作成しますか？ (y/N): ")
        if answer.strip().lower() not in ("y", "yes"):
            print("中止しました。")
            return 0

    created, skipped = create_dirs(targets)
    print(f"完了: 作成 {created} 件 / 既存のためスキップ {skipped} 件")
    print(root)
    return 0


def main(argv: list[str] | None = None) -> int:
    # 出力をファイルやパイプに流すと Windows では cp932/cp1252 になり、
    # 表せない文字で落ちることがあるため、置き換えて続行する
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    try:
        return run(parse_args(argv))
    except ToolError as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\n中止しました。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
