# work-automation-tools

社内作業を自動化する Windows 向けツール集です。
ツールごとにフォルダを分けていて、各フォルダをそのままコピーすれば使えます。

## ツール一覧

| フォルダ | 内容 |
|---|---|
| [make-dirs](make-dirs/) | 設定ファイルで決めたパターンどおりにフォルダ構成を一括作成する |

各ツールのフォルダには、使い方の `README.md` と、コードの読み方を解説した `CODE_GUIDE.md` があります。

同じツールを自分の手で一から作って学びたい人は、[docs/SELF_STUDY_GUIDE.md](docs/SELF_STUDY_GUIDE.md)（自走用ガイド）を参照してください。

## 共通ルール

- 公開リポジトリです。会社名・案件名・社内のパスやサーバー名などはコミットしないでください。
- 各ツールは `.github/workflows/<ツール名>.yml` で、そのフォルダが変わったときだけ Windows 上でテストします。
- `.bat` は CRLF・ASCII のみで保存します（`.gitattributes` で CRLF に揃えています）。

## ツールを追加するとき

1. `<ツール名>/` フォルダを作り、本体・`README.md`・`CODE_GUIDE.md`・`tests/` を置く
2. `.github/workflows/make-dirs.yml` をコピーして `<ツール名>.yml` を作り、`make-dirs` の部分を書き換える
3. この README のツール一覧に 1 行追加する
