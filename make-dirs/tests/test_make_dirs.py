import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import make_dirs
from make_dirs import Pattern, ToolError

PROJECT_DIR = Path(__file__).resolve().parent.parent
SHIPPED_CONFIG = PROJECT_DIR / "config.json"  # 利用者が編集する本番の設定
CONFIG = Path(__file__).resolve().parent / "fixtures" / "config.json"  # テスト専用（固定）

PATTERN2_FOLDERS = ["030.Research", "040.Design", "080.IntegrationTestDesign", "090.IntegrationTesting"]
PATTERN1_FOLDERS = ["030.Research", "040.Design", "050.Coding", "060.UnitTestDesign", "070.UnitTesting", "080.IntegrationTestDesign", "090.IntegrationTesting"]


def expected_dirs(root: Path, folders: list[str], sub: str = "成果物") -> set[Path]:
    result = {root}
    for f in folders:
        result.add(root / f)
        result.add(root / f / sub)
    return result


def actual_dirs(root: Path) -> set[Path]:
    return {root} | {p for p in root.rglob("*") if p.is_dir()}


def write_config(tmp_path: Path, data: dict) -> Path:
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 設定ファイル
# ---------------------------------------------------------------------------
def test_同梱のconfigの全パターンが正しく組み立てられる(tmp_path):
    # 利用者が config.json を編集しても、書き方が正しければ通るテスト
    config = make_dirs.load_config(SHIPPED_CONFIG)
    for pattern in config.patterns:
        assert make_dirs.build_targets(tmp_path / "top", pattern)


def test_テスト用configが読める():
    config = make_dirs.load_config(CONFIG)
    assert [p.folders for p in config.patterns] == [PATTERN1_FOLDERS, PATTERN2_FOLDERS]
    assert all(p.subfolders == ["成果物"] for p in config.patterns)


@pytest.mark.parametrize(
    "pattern",
    [
        {"name": "p", "folders": ["030.Research"], "subfolders": "成果物"},  # [ ] の付け忘れ
        {"name": "p", "folders": "030.Research"},
        {"name": "p", "folders": [{"name": "040.Design", "subfolders": "成果物"}]},
        {"name": "p", "folders": [{"subfolders": []}]},
        {"name": "p", "folders": [123]},
        {"name": 1, "folders": []},
    ],
)
def test_configの型の間違いはエラー(tmp_path, pattern):
    path = write_config(tmp_path, {"patterns": [pattern]})
    with pytest.raises(ToolError, match="設定エラー|name"):
        make_dirs.load_config(path)


def test_BOM付きUTF8のconfigも読める(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(CONFIG.read_text(encoding="utf-8"), encoding="utf-8-sig")
    assert len(make_dirs.load_config(path).patterns) == 2


def test_JSONが壊れていると分かりやすいエラー(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"patterns": [', encoding="utf-8")
    with pytest.raises(ToolError, match="JSON 形式が不正"):
        make_dirs.load_config(path)


def test_configがないとエラー(tmp_path):
    with pytest.raises(ToolError, match="見つかりません"):
        make_dirs.load_config(tmp_path / "none.json")


# ---------------------------------------------------------------------------
# 名前チェック
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["030.Research", "成果物", "050.Coding", "a b"])
def test_正しい名前(name):
    assert make_dirs.check_folder_name(name) is None


@pytest.mark.parametrize("name", ["", "  ", "a:b", "a*b", 'a"b', "a?b", "末尾ピリオド.", "末尾空白 ", "CON", "nul.txt", "COM1"])
def test_使えない名前(name):
    assert make_dirs.check_folder_name(name) is not None


# ---------------------------------------------------------------------------
# パス組み立て
# ---------------------------------------------------------------------------
def test_パターン2の構成(tmp_path):
    pattern = Pattern(name="p2", folders=PATTERN2_FOLDERS, subfolders=["成果物"])
    targets = make_dirs.build_targets(tmp_path, pattern)
    assert set(targets) == expected_dirs(tmp_path, PATTERN2_FOLDERS)
    # 親が子より先に来る
    assert targets.index(tmp_path / "030.Research") < targets.index(tmp_path / "030.Research" / "成果物")


def test_フォルダごとにサブフォルダを変えられる_階層も指定できる(tmp_path):
    pattern = Pattern(
        name="custom",
        folders=[
            "030.Research",
            {"name": "040.Design", "subfolders": ["成果物/レビュー記録", "作業中"]},
            {"name": "999.other", "subfolders": []},
        ],
        subfolders=["成果物"],
    )
    targets = set(make_dirs.build_targets(tmp_path, pattern))
    assert targets == {
        tmp_path,
        tmp_path / "030.Research",
        tmp_path / "030.Research" / "成果物",
        tmp_path / "040.Design",
        tmp_path / "040.Design" / "成果物",
        tmp_path / "040.Design" / "成果物" / "レビュー記録",
        tmp_path / "040.Design" / "作業中",
        tmp_path / "999.other",
    }


def test_設定に不正な名前があればエラー(tmp_path):
    pattern = Pattern(name="bad", folders=["030:Research"], subfolders=[])
    with pytest.raises(ToolError, match="030:Research"):
        make_dirs.build_targets(tmp_path, pattern)


def test_パターンは番号でも名前でも選べる():
    patterns = make_dirs.load_config(CONFIG).patterns
    assert make_dirs.select_pattern(patterns, "2") is patterns[1]
    assert make_dirs.select_pattern(patterns, patterns[0].name) is patterns[0]
    with pytest.raises(ToolError):
        make_dirs.select_pattern(patterns, "3")


def test_トップフォルダの解決(tmp_path):
    assert make_dirs.resolve_root(f'"{tmp_path / "ABC"}"', "") == tmp_path / "ABC"
    assert make_dirs.resolve_root("ABC-001", str(tmp_path)) == tmp_path / "ABC-001"
    with pytest.raises(ToolError):
        make_dirs.resolve_root("  ", "")


# ---------------------------------------------------------------------------
# 実行（main）
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("key, folders", [("1", PATTERN1_FOLDERS), ("2", PATTERN2_FOLDERS)])
def test_mainでフォルダが作られる(tmp_path, key, folders):
    root = tmp_path / "案件ABC"
    assert make_dirs.main([str(root), "-p", key, "-y", "-c", str(CONFIG)]) == 0
    assert actual_dirs(root) == expected_dirs(root, folders)


def test_2回実行しても壊れない(tmp_path, capsys):
    root = tmp_path / "案件ABC"
    args = [str(root), "-p", "2", "-y", "-c", str(CONFIG)]
    assert make_dirs.main(args) == 0
    (root / "030.Research" / "成果物" / "メモ.txt").write_text("消えないこと", encoding="utf-8")
    assert make_dirs.main(args) == 0
    assert "作成 0 件" in capsys.readouterr().out
    assert (root / "030.Research" / "成果物" / "メモ.txt").read_text(encoding="utf-8") == "消えないこと"


def test_同名ファイルがあるとエラー終了(tmp_path, capsys):
    root = tmp_path / "案件ABC"
    root.mkdir()
    (root / "030.Research").write_text("", encoding="utf-8")
    assert make_dirs.main([str(root), "-p", "2", "-y", "-c", str(CONFIG)]) == 1
    assert "同名のファイル" in capsys.readouterr().err


def test_対話形式_nを選ぶと何も作らない(tmp_path, monkeypatch):
    root = tmp_path / "案件ABC"
    answers = iter(["2", str(root), "n"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))
    assert make_dirs.main(["-c", str(CONFIG)]) == 0
    assert not root.exists()


def test_対話形式_yを選ぶと作る(tmp_path, monkeypatch):
    root = tmp_path / "案件ABC"
    answers = iter(["1", f'"{root}"', "y"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))
    assert make_dirs.main(["-c", str(CONFIG)]) == 0
    assert actual_dirs(root) == expected_dirs(root, PATTERN1_FOLDERS)


# ---------------------------------------------------------------------------
# Windows 専用: .bat 経由で起動できること
# ---------------------------------------------------------------------------
@pytest.mark.skipif(sys.platform != "win32", reason="Windows でのみ実行")
def test_batから起動できる(tmp_path):
    root = tmp_path / "案件ABC"
    env = {**os.environ, "MAKE_DIRS_NO_PAUSE": "1"}
    result = subprocess.run(
        ["cmd", "/c", str(PROJECT_DIR / "make-dirs.bat"), str(root), "-p", "2", "-y", "-c", str(CONFIG)],
        env=env,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    assert actual_dirs(root) == expected_dirs(root, PATTERN2_FOLDERS)
