# make-dirs 練習問題の進め方

このブランチ（`exercise/make-dirs`）は**問題用紙**です。`make_dirs.py` の関数の中身が空になっていて、各関数の docstring に「やること」「テストが期待すること」「ヒント」が書いてあります。

テストは完成版（`main`）と同じものが入っています。**赤（失敗）のテストを 1 つずつ緑（成功）に変えていく**のが、そのまま実装の進め方です。

## ブランチの使い分け

| ブランチ | 役割 | 編集するか |
|---|---|---|
| `main` | 完成版（答え） | しない |
| `exercise/make-dirs` | 問題用紙 | しない（汚さない） |
| `practice/make-dirs-1` など | 自分の解答用紙 | ここで実装する |

`practice/` と `exercise/` のブランチでは、GitHub Actions のテストは動きません（実装途中は失敗するのが前提のため）。

## はじめ方

```bash
git fetch origin
git switch -c practice/make-dirs-1 origin/exercise/make-dirs   # 解答用紙を作る
cd make-dirs
python -m pip install -r requirements-dev.txt                 # 初回だけ（pytest を入れる）
python -m pytest                                              # 最初は全部失敗する
```

2 周目は `practice/make-dirs-2` のように、もう一度 `origin/exercise/make-dirs` から作ります。

## おすすめの順番

上から順に、1 つの関数を実装したら、その関数のテストだけを動かして確かめます。

| 順 | 関数 | テストの絞り込み | ガイドの参照先 |
|---|---|---|---|
| 1 | 定数 `INVALID_CHARS` `RESERVED_NAMES` と `check_folder_name` | `python -m pytest -k "正しい名前 or 使えない名前"` | フェーズ5 |
| 2 | `split_rel_path` と `build_targets` | `python -m pytest -k "構成 or サブフォルダ or 不正"` | フェーズ4 |
| 3 | `load_config` | `python -m pytest -k "config or JSON"` | フェーズ3・4 |
| 4 | `select_pattern` と `resolve_root` | `python -m pytest -k "選べる or トップ"` | フェーズ4 |
| 5 | `format_tree` と `create_dirs` | （次の 6 でまとめて確認） | フェーズ4 |
| 6 | `parse_args`、`run`、`main` | `python -m pytest -k "main or 対話 or 2回 or 同名"` | フェーズ4 |
| 7 | 全部 | `python -m pytest -v` | フェーズ6 |

最後に、実際に動かして確かめます。

```bash
python make_dirs.py ./tmp-test -p 2 -y    # できたら tmp-test は手で消す
```

## 詰まったとき

1. docstring の「ヒント」と「テストが期待すること」を読み直す
2. 失敗したテストのエラーメッセージの**最後の行**を読む
3. 15 分止まったら、`docs/SELF_STUDY_GUIDE.md` の「詰まったときの逆引き表」を見る
4. それでも進まなければ、完成版のその関数だけを見る

```bash
git show origin/main:make-dirs/make_dirs.py    # 完成版を表示（ファイルは変わらない）
```

## 答え合わせ

全部のテストが通ったら、完成版との違いを見比べます。違っていても、テストが通っていれば正解です。書き方の違いから学べることを探してください。

```bash
git diff origin/main -- make-dirs/make_dirs.py
```

## 解答をコミットするとき

- コミット先は自分の `practice/...` ブランチです。`exercise/make-dirs` や `main` にはコミットしないでください
- 公開リポジトリなので、push すると試行錯誤の跡も誰でも見られます。社内の名前やパスは書かないでください
